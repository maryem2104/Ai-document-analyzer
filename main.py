from fastapi import FastAPI, UploadFile, File, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from rag import build_index, search
from pdf_utils import pdf_to_text
from prompts import SUMMARY_PROMPT, QUIZ_PROMPT

import ollama
import os
import sqlite3


app = FastAPI()
templates = Jinja2Templates(directory="templates")

PDF_PATH = "storage/course.pdf"
DB_PATH = "database.db"


# =========================
# DATABASE
# =========================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()


init_db()


# =========================
# PAGES
# =========================
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})


# =========================
# AUTH
# =========================
@app.post("/signup")
def signup(email: str = Form(...), password: str = Form(...)):
    email = email.strip()
    password = password.strip()

    if not email or not password:
        return {"error": "email and password are required"}

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO users (email, password) VALUES (?, ?)",
            (email, password)
        )
        conn.commit()
        conn.close()
        return RedirectResponse("/login", status_code=303)

    except sqlite3.IntegrityError:
        conn.close()
        return {"error": "user already exists"}

    except Exception as e:
        conn.close()
        print("SIGNUP ERROR:", e)
        return {"error": "server error during signup"}

@app.post("/login")
def login(email: str = Form(...), password: str = Form(...)):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email=? AND password=?",
        (email,password)
    )

    user = cursor.fetchone()
    conn.close()

    if user is not None:
        return RedirectResponse(url="/", status_code=303)

    return {"error":"invalid credentials"}


# =========================
# PDF UPLOAD + ANALYSIS
# =========================
@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    try:
        content = await file.read()

        os.makedirs("storage", exist_ok=True)

        with open(PDF_PATH, "wb") as f:
            f.write(content)

        text = pdf_to_text(PDF_PATH)

        if len(text.strip()) == 0:
            return {
                "summary": "PDF has no readable text",
                "quiz": "No quiz generated"
            }

        # Build RAG index
        build_index(text)

        summary_prompt = SUMMARY_PROMPT.format(course=text[:12000])
        summary = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": summary_prompt}]
        )

        quiz_prompt = QUIZ_PROMPT.format(course=text[:12000])
        quiz = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": quiz_prompt}]
        )

        return {
            "summary": summary["message"]["content"],
            "quiz": quiz["message"]["content"]
        }

    except Exception as e:
        print("UPLOAD ERROR:", e)
        return {
            "summary": "Server error during analysis",
            "quiz": "Quiz generation failed"
        }


# =========================
# CHAT WITH DOCUMENT
# =========================
@app.post("/ask")
async def ask_question(data: dict):
    try:
        question = data.get("question", "").strip()

        if not question:
            return {"answer": "Question is empty"}

        docs = search(question)
        context = "\n".join(docs)

        prompt = f"""
Answer the question using ONLY the context below.

Context:
{context}

Question:
{question}
"""

        response = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": prompt}]
        )

        return {"answer": response["message"]["content"]}

    except Exception as e:
        print("CHAT ERROR:", e)
        return {"answer": "Server error while answering"}
    