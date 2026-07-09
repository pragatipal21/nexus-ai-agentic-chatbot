from typing import Dict, Any, List
from app.rag.retrieval_service import retrieval_service
import asyncio

async def rag_retrieval_tool(query: str, workspace_id: str, user_id: str, memory_context: str = "", active_documents: List[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    RAG Tool powered by Vector Search, BM25, RRF, and CrossEncoder reranking.
    """
    if active_documents:
        # User specified deterministic scope (Requirement: Orchestration layer determines scope)
        # If there is exactly 1 document, we can filter for that document
        # If there are multiple, we can filter for multiple
        # The retrieval_service will handle filtering
        pass
        
    # Use retrieval service
    retrieved_chunks = await retrieval_service.retrieve(
        query=query, 
        user_id=user_id, 
        workspace_id=workspace_id,
        memory_context=memory_context,
        active_documents=active_documents
    )
    
    # Formulate context for the LLM
    context_blocks = []
    sources = []
    
    for c in retrieved_chunks:
        metadata = c.get("metadata", {})
        source_name = metadata.get("filename", "Unknown")
        page = metadata.get("page_number")
        section = metadata.get("section_name")
        text = c.get("text", "")
        chunk_id = c.get("chunk_id", "")
        
        # Maintain strict structure for the citations UI
        if section:
            context_blocks.append(f"[{source_name} - Section: {section}]\n{text}")
            url_or_page = f"Section: {section}"
        else:
            page_display = page if page is not None else "?"
            context_blocks.append(f"[{source_name} - Page {page_display}]\n{text}")
            url_or_page = str(page_display)
        
        sources.append({
            "title": source_name,
            "url_or_page": url_or_page,
            "chunk_id": chunk_id,
            "confidence_score": c.get("rerank_score", c.get("similarity", 0.0))
        })
        
    context = "\n\n".join(context_blocks)
    
    # Global limit to prevent any LLM payload overflow
    import app.core.config as config
    max_context_chars = config.settings.RAG_MAX_CONTEXT_CHARS
    if len(context) > max_context_chars:
        context = context[:(max_context_chars - 50)] + "\n...[context truncated]"
    
    return {
        "context": context,
        "sources": sources
    }

async def summarization_retrieval_tool(workspace_id: str, user_id: str, active_documents: List[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    Dedicated retrieval tool for document summarization.
    Fetches chronologically ordered chunks uniformly sampled from the vector store.
    Bypasses semantic reranking entirely.
    """
    from app.rag.factories.vector_store_factory import create_vector_store
    import app.core.config as config
    
    settings = config.settings
    collection_name = settings.DOCUMENT_COLLECTION
    
    if not active_documents:
        return {"context": "", "sources": []}
        
    document_ids = [d["id"] for d in active_documents]
    vector_store = create_vector_store()
    
    retrieved_chunks = vector_store.get_document_context(
        collection_name=collection_name,
        document_ids=document_ids,
        user_id=user_id,
        workspace_id=workspace_id,
        chunk_limit=settings.DOCUMENT_SUMMARIZATION_MAX_CHUNKS,
        strategy="uniform"
    )
    
    context_blocks = []
    sources = []
    
    for c in retrieved_chunks:
        metadata = c.get("metadata", {})
        source_name = metadata.get("filename", "Unknown")
        page = metadata.get("page_number")
        section = metadata.get("section_name")
        text = c.get("text", "")
        chunk_id = c.get("chunk_id", "")
        
        if section:
            context_blocks.append(f"[{source_name} - Section: {section}]\n{text}")
            url_or_page = f"Section: {section}"
        else:
            page_display = page if page is not None else "?"
            context_blocks.append(f"[{source_name} - Page {page_display}]\n{text}")
            url_or_page = str(page_display)
            
        sources.append({
            "title": source_name,
            "url_or_page": url_or_page,
            "chunk_id": chunk_id,
            "confidence_score": 1.0
        })
        
    return {
        "context": "\n\n".join(context_blocks),
        "sources": sources
    }
