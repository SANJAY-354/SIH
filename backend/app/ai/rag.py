from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import numpy as np
from pydantic import BaseModel, Field
from app.ai.openai_client import openai_manager
from app.core.config import settings


class DocumentChunk(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = None


class SearchResult(BaseModel):
    chunk: DocumentChunk
    similarity_score: float


class BaseVectorStore(ABC):
    """Abstract interface for Vector Store / RAG indexing."""

    @abstractmethod
    async def add_documents(self, documents: List[DocumentChunk]) -> None:
        pass

    @abstractmethod
    async def similarity_search(self, query_embedding: List[float], top_k: int = 5) -> List[SearchResult]:
        pass


class InMemoryVectorStore(BaseVectorStore):
    """In-memory Vector Store for development, testing, and baseline retrieval."""

    def __init__(self) -> None:
        self.chunks: List[DocumentChunk] = []

    async def add_documents(self, documents: List[DocumentChunk]) -> None:
        self.chunks.extend(documents)

    async def similarity_search(self, query_embedding: List[float], top_k: int = 5) -> List[SearchResult]:
        if not self.chunks:
            return []

        q_vec = np.array(query_embedding, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec)
        if q_norm == 0:
            return []

        results: List[SearchResult] = []
        for doc in self.chunks:
            if doc.embedding is None:
                continue
            d_vec = np.array(doc.embedding, dtype=np.float32)
            d_norm = np.linalg.norm(d_vec)
            if d_norm == 0:
                score = 0.0
            else:
                score = float(np.dot(q_vec, d_vec) / (q_norm * d_norm))
            results.append(SearchResult(chunk=doc, similarity_score=score))

        results.sort(key=lambda r: r.similarity_score, reverse=True)
        return results[:top_k]


class RAGService:
    """RAG Orchestration service for embedding and retrieving compliance context."""

    def __init__(self, vector_store: Optional[BaseVectorStore] = None):
        self.vector_store = vector_store or InMemoryVectorStore()

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector using OpenAI embedding API."""
        if not openai_manager.is_configured:
            # Fallback deterministic mock embedding for testing
            return [0.0] * 1536

        client = openai_manager.get_client()
        response = await client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=text,
        )
        return response.data[0].embedding

    async def retrieve_relevant_context(self, query: str, top_k: int = 5) -> List[SearchResult]:
        query_emb = await self.generate_embedding(query)
        return await self.vector_store.similarity_search(query_emb, top_k=top_k)
