SUMMARY_PROMPT = """
You are an AI tutor.

Summarize the following course clearly for a student.

Course:
{course}
"""


QUIZ_PROMPT = """
You are an AI that generates quizzes.

From the course below generate EXACTLY 5 quiz questions.

Rules:
- Each question must be on a new line
- Use the format below
- Do NOT write explanations
- Do NOT write introductions

FORMAT:

Question 1:
...

Question 2:
...

Question 3:
...

Question 4:
...

Question 5:
...

Course material:
{course}
"""