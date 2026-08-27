import pytest
from app.ai.rag import (
    DocumentChunk,
    InMemoryVectorStore,
    RAGService,
)


@pytest.mark.asyncio
async def test_in_memory_vector_store():
    store = InMemoryVectorStore()
    chunk1 = DocumentChunk(
        id="c1",
        content="Factory effluent regulation section 4.2",
        embedding=[1.0, 0.0, 0.0],
    )
    chunk2 = DocumentChunk(
        id="c2",
        content="Noise level safety guidelines",
        embedding=[0.0, 1.0, 0.0],
    )
    await store.add_documents([chunk1, chunk2])

    # Search with query vector closest to chunk1
    results = await store.similarity_search(query_embedding=[0.9, 0.1, 0.0], top_k=1)
    assert len(results) == 1
    assert results[0].chunk.id == "c1"
    assert results[0].similarity_score > 0.8


@pytest.mark.asyncio
async def test_rag_service_fallback():
    rag = RAGService()
    embedding = await rag.generate_embedding("Test compliance query")
    assert len(embedding) == 1536
