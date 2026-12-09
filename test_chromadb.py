
import chromadb
from app.gemini_service import client

# 1. Sample sentences
texts = [
    "I love learning Artificial Intelligence.",
    "I enjoy studying Machine Learning.",
    "The weather is very hot today."
]

# 2. Generate embeddings for the sentences
response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=texts
)

embeddings = [
    item.values for item in response.embeddings
]

# 3. Create persistent ChromaDB client
chroma_client = chromadb.PersistentClient(
    path="./chroma_db"
)

# 4. Create a collection using cosine distance
collection = chroma_client.get_or_create_collection(
    name="documind_metadata_collection",
    metadata={"hnsw:space": "cosine"}
)

# 5. Store sentences and their embeddings
collection.upsert(
    ids=["chunk_1", "chunk_2", "chunk_3"],
    documents=texts,
    embeddings=embeddings,
    metadatas=[
        {"document_id": "doc_101", "page": 1},
        {"document_id": "doc_101", "page": 2},
        {"document_id": "doc_202", "page": 1}
    ]
)

print("Data stored successfully!")

# 6. Ask a question
question = "I want to study AI and ML."

# 7. Generate embedding for the question
query_response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=question
)

query_embedding = query_response.embeddings[0].values

# 8. Search ChromaDB
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=2,
    where={"document_id": "doc_101"}
)

# 9. Display results
print("\nSearch Question:", question)

for i in range(len(results["ids"][0])):

    print("\nResult:", i + 1)
    print("Text:", results["documents"][0][i])
    print("ID:", results["ids"][0][i])
    print("Metadata:", results["metadatas"][0][i])
    print("Distance:", results["distances"][0][i])
