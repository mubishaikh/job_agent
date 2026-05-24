from qdrant_client.models import PointStruct, VectorParams, Distance
from app.core.vector_db import get_qdrant_client
import uuid
import numpy as np

# In a real scenario, you would use sentence-transformers or Gemini Embeddings
# to convert text to vectors. Here we mock the embedding dimension.

COLLECTION_NAME = "career_knowledge_base"
VECTOR_SIZE = 768 # Standard size for many models (e.g., BERT, or specific Gemini embedding sizes)

class KnowledgeBaseAgent:
    def __init__(self):
        self.qdrant = get_qdrant_client()
        self._ensure_collection()

    def _ensure_collection(self):
        try:
            collections = self.qdrant.get_collections().collections
            if not any(c.name == COLLECTION_NAME for c in collections):
                self.qdrant.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
                )
        except Exception as e:
            print(f"Error ensuring Qdrant collection: {e}")

    def _mock_embed(self, text: str) -> list[float]:
        """Mock embedding function. Replace with actual LLM embedding call."""
        return np.random.rand(VECTOR_SIZE).tolist()

    def store_memory(self, memory_type: str, content: str, metadata: dict = None):
        """Stores a memory (e.g., past application, recruiter chat) in the vector DB."""
        if metadata is None:
            metadata = {}
        metadata['type'] = memory_type
        
        vector = self._mock_embed(content)
        
        try:
            self.qdrant.upsert(
                collection_name=COLLECTION_NAME,
                points=[
                    PointStruct(
                        id=str(uuid.uuid4()),
                        vector=vector,
                        payload={"content": content, "metadata": metadata}
                    )
                ]
            )
        except Exception as e:
            print(f"Error storing memory: {e}")

    def retrieve_relevant_memories(self, query: str, limit: int = 3) -> list[dict]:
        """Retrieves semantically relevant memories."""
        vector = self._mock_embed(query)
        
        try:
            results = self.qdrant.search(
                collection_name=COLLECTION_NAME,
                query_vector=vector,
                limit=limit
            )
            return [hit.payload for hit in results]
        except Exception as e:
            print(f"Error retrieving memories: {e}")
            return []

knowledge_base_agent = KnowledgeBaseAgent()
