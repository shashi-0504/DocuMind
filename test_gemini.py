from app.gemini_service import ask_document_question

document = """
Name: Rahul
Qualification: B.Tech Computer Science
"""

question = "What is the qualification?"

try:
    answer = ask_document_question(document, question)
    print(answer)

except Exception as error:
    print("Error:", error)