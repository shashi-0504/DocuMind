
from contextlib import contextmanager
from fastapi import FastAPI, UploadFile, File, HTTPException
from pathlib import Path
import shutil
import uuid
import zipfile
import chromadb
import sqlite3
import re

from google.genai.errors import ServerError

from app.document_processor import (
    extract_document,
    create_document_chunks
)

from app.gemini_service import (
    client,
    ask_document_question,
    rewrite_retrieval_query,
    summarize_document,
    extract_document_information
)


app = FastAPI(title="DocuMind API")


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024

DATABASE_PATH = "documind.db"


# --------------------------------------------------
# SQLITE DATABASE
# --------------------------------------------------

@contextmanager
def get_db_connection():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database():

    with get_db_connection() as connection:

        # Create conversations table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                document_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Safely migrate existing databases
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()
        ]

        if "document_id" not in columns:

            connection.execute("""
                ALTER TABLE conversations
                ADD COLUMN document_id TEXT
            """)

        # Create messages table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(conversation_id)
            )
        """)

        # Improve conversation history lookup
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id)
        """)


initialize_database()


def save_message(conversation_id, question, answer):

    with get_db_connection() as connection:

        connection.execute(
            """
            INSERT INTO messages
            (conversation_id, question, answer)
            VALUES (?, ?, ?)
            """,
            (conversation_id, question, answer)
        )


def get_chat_history(conversation_id, limit=6):

    with get_db_connection() as connection:

        rows = connection.execute(
            """
            SELECT question, answer
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (conversation_id, limit)
        ).fetchall()

    return [
        {
            "question": row["question"],
            "answer": row["answer"]
        }
        for row in reversed(rows)
    ]


# --------------------------------------------------
# CHROMADB
# --------------------------------------------------

chroma_client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = chroma_client.get_or_create_collection(
    name="documind_documents",
    metadata={"hnsw:space": "cosine"}
)


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to DocuMind API"
    }


# --------------------------------------------------
# CONVERSATION APIs
# --------------------------------------------------

# CREATE NEW CONVERSATION

@app.post("/conversations")
def create_conversation():

    conversation_id = str(uuid.uuid4())

    with get_db_connection() as connection:

        connection.execute(
            """
            INSERT INTO conversations (conversation_id)
            VALUES (?)
            """,
            (conversation_id,)
        )

    return {
        "conversation_id": conversation_id,
        "message": "New conversation created successfully"
    }


# LIST ALL CONVERSATIONS

@app.get("/conversations")
def list_conversations():

    with get_db_connection() as connection:

        rows = connection.execute("""
            SELECT
                c.conversation_id,
                c.document_id,
                c.created_at,
                COUNT(m.id) AS total_messages,
                MAX(m.created_at) AS last_message_at,

                (
                    SELECT question
                    FROM messages
                    WHERE conversation_id = c.conversation_id
                    ORDER BY id ASC
                    LIMIT 1
                ) AS first_question

            FROM conversations c

            LEFT JOIN messages m
                ON c.conversation_id = m.conversation_id

            GROUP BY c.conversation_id

            ORDER BY
                COALESCE(MAX(m.created_at), c.created_at) DESC

        """).fetchall()

    return {
        "conversations": [
            dict(row) for row in rows
        ],
        "total_conversations": len(rows)
    }


# GET A PARTICULAR CONVERSATION

@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):

    with get_db_connection() as connection:

        conversation = connection.execute(
            """
            SELECT conversation_id, document_id
            FROM conversations
            WHERE conversation_id = ?
            """,
            (conversation_id,)
        ).fetchone()

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    messages = get_chat_history(
        conversation_id,
        limit=100000
    )

    return {
        "conversation_id": conversation_id,
        "document_id": conversation["document_id"],
        "messages": messages,
        "total_messages": len(messages)
    }


# DELETE / CLEAR A CONVERSATION

@app.delete("/conversations/{conversation_id}")
def clear_conversation(conversation_id: str):

    with get_db_connection() as connection:

        conversation = connection.execute(
            """
            SELECT conversation_id
            FROM conversations
            WHERE conversation_id = ?
            """,
            (conversation_id,)
        ).fetchone()

        if not conversation:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        connection.execute(
            """
            DELETE FROM messages
            WHERE conversation_id = ?
            """,
            (conversation_id,)
        )

    return {
        "conversation_id": conversation_id,
        "message": "Conversation cleared successfully"
    }


# --------------------------------------------------
# EMBEDDINGS
# --------------------------------------------------

def generate_embeddings(texts):

    embeddings = []

    for i in range(0, len(texts), 50):

        batch = texts[i:i + 50]

        response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=batch
        )

        embeddings.extend([
            item.values for item in response.embeddings
        ])

    return embeddings


# --------------------------------------------------
# DOCUMENT UPLOAD
# --------------------------------------------------

@app.post("/upload")
def upload_document(file: UploadFile = File(...)):

    extension = Path(file.filename).suffix.lower()

    if extension not in [".pdf", ".docx"]:

        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    file_signature = file.file.read(5)

    if extension == ".pdf" and file_signature != b"%PDF-":

        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file content"
        )

    file.file.seek(0)

    file_size = 0

    while chunk := file.file.read(1024 * 1024):

        file_size += len(chunk)

        if file_size > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail="File size exceeds the 10 MB limit"
            )

    file.file.seek(0)

    if extension == ".docx":

        try:

            with zipfile.ZipFile(file.file) as docx_file:

                required_files = {
                    "[Content_Types].xml",
                    "word/document.xml"
                }

                if not required_files.issubset(
                    docx_file.namelist()
                ):

                    raise HTTPException(
                        status_code=400,
                        detail="Invalid DOCX file structure"
                    )

        except zipfile.BadZipFile:

            raise HTTPException(
                status_code=400,
                detail="Invalid DOCX file"
            )

    file.file.seek(0)

    file_path = UPLOAD_DIR / f"{uuid.uuid4()}{extension}"
    document_id = str(uuid.uuid4())

    try:

        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        pages = extract_document(str(file_path))

        chunks = create_document_chunks(pages)

        if not chunks:
            raise ValueError("No document chunks created")

        chunk_texts = [
            chunk["text"] for chunk in chunks
        ]

        embeddings = generate_embeddings(chunk_texts)

        chunk_ids = [
            str(uuid.uuid4()) for _ in chunks
        ]

        metadatas = []

        for chunk in chunks:

            metadata = {
                "document_id": document_id
            }

            if chunk["page"] is not None:
                metadata["page"] = chunk["page"]

            metadatas.append(metadata)

        collection.upsert(
            ids=chunk_ids,
            documents=chunk_texts,
            embeddings=embeddings,
            metadatas=metadatas
        )

        return {
            "document_id": document_id,
            "filename": file.filename,
            "total_chunks": len(chunks),
            "message": "Document uploaded and indexed successfully"
        }

    except HTTPException:

        file_path.unlink(missing_ok=True)
        raise

    except ServerError:

        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=503,
            detail="Gemini is temporarily unavailable. Please try again later."
        )

    except Exception as error:

        print("Upload error:", error)

        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Unable to process this document"
        )

    finally:
        file.file.close()


# --------------------------------------------------
# DOCUMENT SUMMARIZATION
# --------------------------------------------------

@app.post("/summarize")
def summarize_uploaded_document(document_id: str):

    try:

        stored_document = collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"]
        )

        if not stored_document["ids"]:

            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        document_chunks = []

        for index, chunk_text in enumerate(
            stored_document["documents"]
        ):

            metadata = stored_document["metadatas"][index]

            page = metadata.get("page")

            if page is not None:

                document_chunks.append(
                    f"Page {page}:\n{chunk_text}"
                )

            else:

                document_chunks.append(chunk_text)

        document_text = "\n\n".join(document_chunks)

        if not document_text.strip():

            raise HTTPException(
                status_code=400,
                detail="Document contains no readable text"
            )

        summary = summarize_document(document_text)

        return {
            "document_id": document_id,
            "summary": summary,
            "message": "Document summarized successfully"
        }

    except HTTPException:
        raise

    except ServerError:

        raise HTTPException(
            status_code=503,
            detail="Gemini is temporarily unavailable. Please try again later."
        )

    except Exception as error:

        print("Document summarization error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to summarize this document"
        )


# --------------------------------------------------
# STRUCTURED INFORMATION EXTRACTION
# --------------------------------------------------

@app.post("/extract")
def extract_information(
    document_id: str,
    extraction_type: str
):

    if not extraction_type.strip():

        raise HTTPException(
            status_code=400,
            detail="Extraction type cannot be empty"
        )

    try:

        stored_document = collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"]
        )

        if not stored_document["ids"]:

            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        document_chunks = []

        for index, chunk_text in enumerate(
            stored_document["documents"]
        ):

            metadata = stored_document["metadatas"][index]
            page = metadata.get("page")

            if page is not None:

                document_chunks.append(
                    f"Page {page}:\n{chunk_text}"
                )

            else:

                document_chunks.append(chunk_text)

        document_text = "\n\n".join(document_chunks)

        if not document_text.strip():

            raise HTTPException(
                status_code=400,
                detail="Document contains no readable text"
            )

        extracted_information = extract_document_information(
            document_text,
            extraction_type
        )

        return {
            "document_id": document_id,
            "extraction_type": extraction_type,
            "extracted_information": extracted_information,
            "message": "Document information extracted successfully"
        }

    except HTTPException:
        raise

    except ServerError:

        raise HTTPException(
            status_code=503,
            detail="Gemini is temporarily unavailable. Please try again later."
        )

    except Exception as error:

        print("Document information extraction error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to extract information from this document"
        )


# --------------------------------------------------
# RETRIEVAL HELPERS
# --------------------------------------------------

def retrieve_chunks(query_embedding, document_id, top_k=6):

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"document_id": document_id},
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    chunks = []

    for index, chunk_id in enumerate(results["ids"][0]):

        chunks.append({
            "id": chunk_id,
            "text": results["documents"][0][index],
            "metadata": results["metadatas"][0][index],
            "distance": results["distances"][0][index]
        })

    return chunks


def normalize_chunk(text):

    return re.sub(
        r"\s+",
        " ",
        text
    ).strip().lower()


def combine_retrieval_results(
    normal_results,
    contextual_results,
    top_k=4
):

    # Reciprocal Rank Fusion

    scores = {}
    chunk_data = {}

    rankings = [
        normal_results,
        contextual_results
    ]

    for ranking in rankings:

        for rank, chunk in enumerate(ranking, start=1):

            chunk_id = chunk["id"]

            score = 1 / (60 + rank)

            scores[chunk_id] = (
                scores.get(chunk_id, 0) + score
            )

            chunk_data[chunk_id] = chunk

    ranked_chunks = sorted(
        scores.keys(),
        key=lambda chunk_id: scores[chunk_id],
        reverse=True
    )

    selected_chunks = []
    seen_text = set()

    for chunk_id in ranked_chunks:

        chunk = chunk_data[chunk_id]

        normalized_text = normalize_chunk(
            chunk["text"]
        )

        if normalized_text in seen_text:
            continue

        seen_text.add(normalized_text)

        selected_chunks.append(chunk)

        if len(selected_chunks) >= top_k:
            break

    return selected_chunks


# --------------------------------------------------
# ASK DOCUMENT QUESTION
# --------------------------------------------------

@app.post("/ask")
def ask_question(
    document_id: str,
    question: str,
    conversation_id: str = None
):

    if not question.strip():

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:

        # Check document existence

        stored_chunks = collection.get(
            where={"document_id": document_id},
            include=["metadatas"]
        )

        total_document_chunks = len(stored_chunks["ids"])

        if total_document_chunks == 0:

            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        # ------------------------------------------
        # CREATE OR VALIDATE CONVERSATION
        # ------------------------------------------

        if conversation_id is None:

            conversation_id = str(uuid.uuid4())

            with get_db_connection() as connection:

                connection.execute(
                    """
                    INSERT INTO conversations
                    (conversation_id, document_id)
                    VALUES (?, ?)
                    """,
                    (conversation_id, document_id)
                )

        else:

            with get_db_connection() as connection:

                conversation = connection.execute(
                    """
                    SELECT conversation_id, document_id
                    FROM conversations
                    WHERE conversation_id = ?
                    """,
                    (conversation_id,)
                ).fetchone()

                if not conversation:

                    raise HTTPException(
                        status_code=404,
                        detail="Conversation not found. Create a conversation first."
                    )

                # Attach older conversations to the current document
                if conversation["document_id"] is None:

                    connection.execute(
                        """
                        UPDATE conversations
                        SET document_id = ?
                        WHERE conversation_id = ?
                        """,
                        (document_id, conversation_id)
                    )

                elif conversation["document_id"] != document_id:

                    raise HTTPException(
                        status_code=400,
                        detail="This conversation belongs to a different document."
                    )

        # ------------------------------------------
        # LOAD CONVERSATION HISTORY
        # ------------------------------------------

        chat_history = get_chat_history(
            conversation_id
        )

        # ------------------------------------------
        # 1. NORMAL RETRIEVAL
        # ------------------------------------------

        normal_response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=question
        )

        normal_embedding = (
            normal_response.embeddings[0].values
        )

        normal_results = retrieve_chunks(
            normal_embedding,
            document_id,
            top_k=min(6, total_document_chunks)
        )

        # ------------------------------------------
        # 2. CONVERSATION-AWARE RETRIEVAL
        # ------------------------------------------

        contextual_query = rewrite_retrieval_query(
            question,
            chat_history
        )

        contextual_response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=contextual_query
        )

        contextual_embedding = (
            contextual_response.embeddings[0].values
        )

        contextual_results = retrieve_chunks(
            contextual_embedding,
            document_id,
            top_k=min(6, total_document_chunks)
        )

        # ------------------------------------------
        # 3. COMBINE RETRIEVAL RESULTS
        # ------------------------------------------

        selected_chunks = combine_retrieval_results(
            normal_results,
            contextual_results,
            top_k=4
        )

        # Prepare document context

        context_parts = []

        for chunk in selected_chunks:

            page = chunk["metadata"].get("page")

            if page is not None:

                context_parts.append(
                    f"Page {page}:\n{chunk['text']}"
                )

            else:

                context_parts.append(chunk["text"])

        document_context = "\n\n".join(context_parts)

        # ------------------------------------------
        # DEBUG INFORMATION
        # ------------------------------------------

        print("\n========== RETRIEVAL COMPARISON ==========")

        print("\nNormal retrieval:")

        for index, chunk in enumerate(
            normal_results,
            start=1
        ):

            print(
                f"\n{index}. Distance: {chunk['distance']}"
            )

            print(chunk["text"])

        print("\nContextual query:")
        print(contextual_query)

        print("\nContextual retrieval:")

        for index, chunk in enumerate(
            contextual_results,
            start=1
        ):

            print(
                f"\n{index}. Distance: {chunk['distance']}"
            )

            print(chunk["text"])

        print("\nFinal selected chunks:")

        for index, chunk in enumerate(
            selected_chunks,
            start=1
        ):

            print(f"\nChunk {index}")
            print("Page:", chunk["metadata"].get("page"))
            print("Content:", chunk["text"])

        print("\n==========================================\n")

        # ------------------------------------------
        # GENERATE ANSWER
        # ------------------------------------------

        answer = ask_document_question(
            document_context,
            question,
            chat_history
        )

        # Save conversation persistently

        save_message(
            conversation_id,
            question,
            answer
        )

        # ------------------------------------------
        # API RESPONSE
        # ------------------------------------------

        return {
            "document_id": document_id,
            "conversation_id": conversation_id,
            "question": question,
            "contextual_query": contextual_query,

            "normal_retrieved_chunks": [
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "page": chunk["metadata"].get("page"),
                    "distance": chunk["distance"]
                }
                for chunk in normal_results
            ],

            "contextual_retrieved_chunks": [
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "page": chunk["metadata"].get("page"),
                    "distance": chunk["distance"]
                }
                for chunk in contextual_results
            ],

            "final_retrieved_chunks": [
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "page": chunk["metadata"].get("page"),
                    "distance": chunk["distance"]
                }
                for chunk in selected_chunks
            ],

            "answer": answer
        }

    except HTTPException:
        raise

    except ServerError:

        raise HTTPException(
            status_code=503,
            detail="Gemini is temporarily unavailable. Please try again later."
        )

    except Exception as error:

        print("Question answering error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to answer this question"
        )
