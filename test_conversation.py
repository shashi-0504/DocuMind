
from app.gemini_service import ask_document_question

# Sample document content
document_context = """
The report discusses the following machine learning models:

1. Linear Regression
2. Decision Trees
3. Random Forests
4. Neural Networks
"""

# Previous conversation
chat_history = [
    {
        "question": "What machine learning models are discussed in this report?",
        "answer": """
        The report discusses:
        1. Linear Regression
        2. Decision Trees
        3. Random Forests
        4. Neural Networks
        """
    }
]

# Follow-up question
question = "What is the third model"

# Generate response
answer = ask_document_question(
    document_context,
    question,
    chat_history
)

print("\nDocuMind Response:\n")
print(answer)
