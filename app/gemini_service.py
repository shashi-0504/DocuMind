
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found. Check your .env file.")

client = genai.Client(
    api_key=API_KEY,
    http_options={
        "timeout": 300000
    }
)


def generate_response(prompt):

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    return response.text


def rewrite_retrieval_query(question, chat_history=None):

    if not chat_history:
        return question

    history_text = ""

    for item in chat_history[-3:]:
        history_text += f"""
User: {item["question"]}
DocuMind: {item["answer"]}
"""

    prompt = f"""
You are a search query rewriting assistant.

Rewrite the user's latest question into one standalone
document-search query.

Use the conversation history to resolve references such as:
- it
- that
- the third one
- the previous model
- explain more
- its advantages

Rules:
1. Preserve the exact meaning of the latest question.
2. Resolve references using conversation history.
3. Include the relevant subject or entity.
4. Do not answer the question.
5. Do not add facts that are not in the conversation.
6. Return only the rewritten search query.

CONVERSATION HISTORY:
{history_text}

LATEST QUESTION:
{question}

STANDALONE SEARCH QUERY:
"""

    return generate_response(prompt).strip()


def ask_document_question(
    document_text,
    question,
    chat_history=None
):

    history_text = ""

    if chat_history:
        for item in chat_history[-6:]:
            history_text += f"""
User: {item["question"]}
DocuMind: {item["answer"]}
"""

    prompt = f"""
You are DocuMind, an intelligent AI document assistant.

Answer the user's latest question using the retrieved
document context and previous conversation.

DOCUMENT CONTEXT:
{document_text}

PREVIOUS CONVERSATION:
{history_text}

CURRENT QUESTION:
{question}

INSTRUCTIONS:

1. Understand the current question using conversation history.
2. Resolve references such as "it", "that", "the second one",
   and "explain more".
3. Give natural, conversational and helpful answers.
4. Explain concepts clearly when requested.
5. Use bullet points or numbered lists when appropriate.
6. Avoid unnecessarily repeating previous answers.
7. Do not invent document-specific facts.
8. If the retrieved context does not contain the required
   information, clearly explain that.
9. Do not include page citations.
10. Distinguish document information from general knowledge.
11. Clearly distinguish between:
    - Algorithms mentioned as possible approaches.
    - Algorithms actually implemented in the project.
    - Algorithms proposed for future work.
12. Never assume that an algorithm mentioned in the
    document was actually implemented.
13. When asked which algorithms were implemented,
    identify only those explicitly supported by the document.
14. Preserve the document's original meaning and terminology.
15. Do not confuse theoretical discussion with implementation.

Generate an accurate and helpful answer.
"""

    return generate_response(prompt)


def summarize_document(document_text):

    if not document_text or not document_text.strip():
        raise ValueError("Document text is empty")

    prompt = f"""
You are DocuMind, an intelligent document summarization assistant.

Summarize the following document using only the information provided.

Use this structure:

1. Document Overview
   - Explain the main purpose of the document.

2. Key Topics
   - List the important topics discussed.

3. Important Findings
   - Highlight the major findings, results, or observations.

4. Important Technical Details
   - Include relevant technologies, methods, algorithms, and tools.

5. Conclusion
   - Summarize the overall conclusion of the document.

INSTRUCTIONS:

1. Preserve the original meaning.
2. Use simple and clear language.
3. Include important facts and figures.
4. Do not invent information.
5. If a section is not covered in the document,
   mention that it is not specified.
6. Avoid unnecessary repetition.
7. Clearly distinguish proposed methods from implemented methods.

DOCUMENT CONTENT:

{document_text}

Generate the summary:
"""

    return generate_response(prompt)


def extract_document_information(document_text, extraction_type):

    if not document_text or not document_text.strip():
        raise ValueError("Document text is empty")

    if not extraction_type or not extraction_type.strip():
        raise ValueError("Extraction type cannot be empty")

    prompt = f"""
You are DocuMind, an intelligent document information extraction assistant.

Your task is to extract specific information from the supplied document.

INFORMATION REQUESTED:
{extraction_type}

DOCUMENT CONTENT:
{document_text}

INSTRUCTIONS:

1. Extract only information supported by the document.
2. Do not invent, assume, or add missing information.
3. Preserve names, dates, values, units, and technical terminology.
4. Include all relevant matching information found in the document.
5. Avoid duplicate entries.
6. If the requested information is not available,
   clearly state that it is not specified in the document.
7. Do not confuse proposed methods with implemented methods.
8. Distinguish between completed tasks and future plans.
9. Organize the extracted information using clear headings and bullet points.
10. Include a short source context or page number only when available
    in the supplied document text.

Return only the extracted information.
"""

    return generate_response(prompt)
