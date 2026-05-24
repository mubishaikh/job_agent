from qdrant_client import QdrantClient
from app.core.config import settings

# For async operations, qdrant-client provides AsyncQdrantClient but standard QdrantClient is often sufficient depending on the workload.
# Using standard for simplicity, but can upgrade to AsyncQdrantClient if needed.
qdrant_client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)

def get_qdrant_client():
    return qdrant_client
