import ollama
import numpy as np
import faiss

chunks = []
index = None


def chunk_text(text, size=500, overlap=100):

    result = []

    start = 0

    while start < len(text):

        end = start + size

        result.append(text[start:end])

        start += size - overlap

    return result


def embed(text):

    response = ollama.embeddings(
        model="phi3",
        prompt=text
    )

    return np.array(response["embedding"], dtype="float32")


def build_index(text):

    global chunks
    global index

    chunks = chunk_text(text)

    if len(chunks) == 0:
        raise ValueError("No text extracted")

    embeddings = [embed(c) for c in chunks]

    dim = len(embeddings[0])

    index = faiss.IndexFlatL2(dim)

    index.add(np.array(embeddings))


def search(query, k=3):

    global index

    if index is None:
        return ["Please upload a document first"]

    query_vec = embed(query)

    D, I = index.search(np.array([query_vec]), k)

    return [chunks[i] for i in I[0]]