from app.gemini_service import client
import numpy as np

texts = [
    "I love learning Artificial Intelligence.",
    "I enjoy studying Machine Learning.",
    "The weather is very hot today."
]

response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=texts
)

embeddings = [
    np.array(item.values)
    for item in response.embeddings
]


def cosine_similarity(vector1, vector2):

    dot_product = np.dot(vector1, vector2)

    magnitude1 = np.linalg.norm(vector1)
    magnitude2 = np.linalg.norm(vector2)

    similarity = dot_product / (magnitude1 * magnitude2)

    return similarity


print("Sentence 1 vs Sentence 2:",
      cosine_similarity(embeddings[0], embeddings[1]))

print("Sentence 1 vs Sentence 3:",
      cosine_similarity(embeddings[0], embeddings[2]))

print("Sentence 2 vs Sentence 3:",
      cosine_similarity(embeddings[1], embeddings[2]))  