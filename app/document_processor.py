
from pypdf import PdfReader
import docx2txt
import re
from langchain_text_splitters import RecursiveCharacterTextSplitter


def clean_text(text):

    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_document(text):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    return splitter.split_text(text)


def extract_pdf(file_path):

    reader = PdfReader(file_path)

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""
        cleaned_text = clean_text(text)

        if cleaned_text:
            pages.append({
                "page": page_number,
                "text": cleaned_text
            })

    return pages


def extract_docx(file_path):

    text = docx2txt.process(file_path)
    cleaned_text = clean_text(text)

    return [{
        "page": None,
        "text": cleaned_text
    }] if cleaned_text else []


def extract_document(file_path):

    if file_path.endswith(".pdf"):
        pages = extract_pdf(file_path)

    elif file_path.endswith(".docx"):
        pages = extract_docx(file_path)

    else:
        raise ValueError("Unsupported file format")

    if not pages:
        raise ValueError(
            "The document contains no extractable text"
        )

    return pages


def create_document_chunks(pages):

    chunks = []
    seen_chunks = set()

    for page in pages:

        page_chunks = split_document(page["text"])

        for chunk in page_chunks:

            normalized_chunk = re.sub(
                r"\s+",
                " ",
                chunk
            ).strip().lower()

            if not normalized_chunk:
                continue

            # Avoid storing exact duplicate chunks
            if normalized_chunk in seen_chunks:
                continue

            seen_chunks.add(normalized_chunk)

            chunks.append({
                "text": chunk,
                "page": page["page"]
            })

    return chunks
