
from app.document_processor import split_document

text = """
DocuMind is a document intelligence application.
Users can upload PDF and DOCX documents.
They can ask questions and receive AI-generated answers.
The application uses document processing and retrieval techniques.
""" * 20

chunks = split_document(text)

print("Total chunks:", len(chunks))

for i, chunk in enumerate(chunks):
    print(f"\nChunk {i + 1}:")
    print(chunk)

    print("Character count:", len(chunk))
