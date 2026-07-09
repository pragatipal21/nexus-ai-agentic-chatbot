import asyncio
from typing import List, Dict, Any, Tuple
from groq import AsyncGroq
from app.core.config import settings
from app.rag.embedding_service import embedding_service
from app.rag.dependencies import vector_store
from app.rag.bm25_store import bm25_store
from app.rag.cross_encoder import cross_encoder
import logging

logger = logging.getLogger(__name__)

class RetrievalService:
    def __init__(self):
        self.groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY, timeout=10.0)

    async def _analyze_and_rewrite_query(self, query: str, memory_context: str = "", active_documents: List[Dict[str, str]] = None) -> List[str]:
        """
        Determines if a query is simple or complex. If complex, generates 3 variations using memory context.
        Returns the original query plus variations (if any).
        """
        system_prompt = (
            "You are a search query optimizer. The user will provide a query. "
            "Rewrite this search query into a fully standalone search query that includes all necessary context (e.g., document names, subjects). "
            "Then, generate 3 variations of the rewritten query. "
            "Return ONLY the three queries, one per line. Do not include bullet points, numbering, or intro text."
        )
        
        context_msg = f"User Query: {query}"
        if memory_context:
            context_msg = f"Memory Context:\n{memory_context}\n\nUser Query: {query}"
            
        if active_documents:
            doc_names = [d.get("filename", "Unknown") for d in active_documents]
            context_msg += f"\n\nNote: The user is currently viewing these active documents: {', '.join(doc_names)}. Keep this in mind when rewriting relative terms like 'this document'."
        
        try:
            response = await self.groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": context_msg}
                ],
                model=settings.GROQ_MODEL_FAST,
                temperature=0.3,
                max_tokens=150
            )
            content = response.choices[0].message.content.strip()
            variations = [line.strip() for line in content.split("\n") if line.strip()][:3]
            
            # Ensure the original query is always included
            queries = [query]
            for var in variations:
                # Basic cleaning to remove accidental bullets if Groq disobeys
                clean_var = var.lstrip("1234567890.-* ")
                if clean_var and clean_var not in queries:
                    queries.append(clean_var)
            return queries
        except Exception as e:
            logger.error(f"Query rewriting failed: {e}")
            return [query]

    def _reciprocal_rank_fusion(self, vector_results: List[Dict[str, Any]], bm25_results: List[Dict[str, Any]], top_k: int = 20) -> List[Dict[str, Any]]:
        """
        Merges results using RRF.
        """
        k = settings.RRF_K
        chunk_map = {}
        rrf_scores = {}
        
        # Rank vector results
        for rank, chunk in enumerate(vector_results):
            cid = chunk["chunk_id"]
            chunk_map[cid] = chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (k + rank + 1))
            
        # Rank BM25 results
        for rank, chunk in enumerate(bm25_results):
            cid = chunk["chunk_id"]
            if cid not in chunk_map:
                chunk_map[cid] = chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (k + rank + 1))
            
        # Sort by RRF score
        sorted_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)
        
        # Build final list
        merged = []
        for cid in sorted_cids[:top_k]:
            merged.append(chunk_map[cid])
            
        return merged

    async def _vector_search_multi(self, queries: List[str], user_id: str, workspace_id: str, collection_name: str, active_document_ids: List[str] = None) -> List[Dict[str, Any]]:
        """
        Generates embeddings for all query variations and searches vector store.
        """
        embeddings = embedding_service.generate_embeddings(queries)
        all_results = []
        seen = set()
        
        for q_emb in embeddings:
            results = vector_store.search(
                collection_name=collection_name,
                query_embedding=q_emb,
                user_id=user_id,
                workspace_id=workspace_id,
                top_k=settings.TOP_K_RETRIEVAL,
                active_document_ids=active_document_ids
            )
            for res in results:
                if res["chunk_id"] not in seen:
                    seen.add(res["chunk_id"])
                    all_results.append(res)
                    
        # Sort by similarity
        all_results.sort(key=lambda x: x["similarity"], reverse=True)
        return all_results[:settings.TOP_K_RETRIEVAL]

    async def _bm25_search_multi(self, queries: List[str], workspace_id: str, active_document_ids: List[str] = None) -> List[Dict[str, Any]]:
        """
        Searches BM25 index for all query variations.
        """
        all_results = []
        seen = set()
        
        for query in queries:
            results = bm25_store.search(
                workspace_id=workspace_id,
                query=query,
                top_k=settings.TOP_K_RETRIEVAL,
                active_document_ids=active_document_ids
            )
            for res in results:
                if res["chunk_id"] not in seen:
                    seen.add(res["chunk_id"])
                    all_results.append(res)
                    
        all_results.sort(key=lambda x: x["bm25_score"], reverse=True)
        return all_results[:settings.TOP_K_RETRIEVAL]

    async def retrieve_with_trace(self, query: str, user_id: str, workspace_id: str, collection_name: str = settings.DOCUMENT_COLLECTION, memory_context: str = "", active_documents: List[Dict[str, str]] = None) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        import time
        trace = {}
        
        # If the orchestrator explicitly passes an empty list [], it means "no documents in scope".
        # We must NOT fall back to searching the entire workspace.
        if active_documents is not None and len(active_documents) == 0:
            trace["Error"] = "Deterministic scope is empty. Aborting retrieval."
            return [], trace
            
        active_document_ids = [d["id"] for d in active_documents] if active_documents else None
        
        # 1. Query Analysis & Rewriting
        t0 = time.perf_counter()
        queries = await self._analyze_and_rewrite_query(query, memory_context, active_documents)
        trace["Query_Transformation_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        trace["Rewritten_Queries"] = queries
        
        # 2. Hybrid Search (Concurrent)
        t1 = time.perf_counter()
        vector_task = asyncio.create_task(self._vector_search_multi(queries, user_id, workspace_id, collection_name, active_document_ids))
        bm25_task = asyncio.create_task(self._bm25_search_multi(queries, workspace_id, active_document_ids))
        
        vector_results, bm25_results = await asyncio.gather(vector_task, bm25_task)
        trace["Vector_Search_ms"] = round((time.perf_counter() - t1) * 1000, 2)
        trace["BM25_Search_ms"] = trace["Vector_Search_ms"] # Concurrent
        
        trace["Vector_Hits"] = len(vector_results)
        trace["BM25_Hits"] = len(bm25_results)
        
        # 3. Reciprocal Rank Fusion
        t2 = time.perf_counter()
        merged_results = self._reciprocal_rank_fusion(vector_results, bm25_results, top_k=settings.TOP_K_RETRIEVAL)
        trace["RRF_Fusion_ms"] = round((time.perf_counter() - t2) * 1000, 2)
        trace["RRF_Merged_Results"] = len(merged_results)
        
        # 4. Cross-Encoder Reranking
        t3 = time.perf_counter()
        final_results = cross_encoder.rerank(queries, merged_results, top_k=settings.TOP_K_FINAL)
        trace["Cross_Encoder_ms"] = round((time.perf_counter() - t3) * 1000, 2)
        trace["Reranked_Chunks"] = len(final_results)
        
        # 4.5 Section Assembly (Fetch and merge adjacent chunks for the same section)
        t4 = time.perf_counter()
        assembled_results = []
        seen_sections = set()
        seen_chunks = set()
        
        for chunk in final_results:
            meta = chunk.get("metadata", {})
            doc_id = meta.get("document_id")
            section = meta.get("section_name")
            chunk_id = chunk.get("chunk_id")
            
            if doc_id and section:
                sec_key = f"{doc_id}_{section}"
                if sec_key not in seen_sections:
                    seen_sections.add(sec_key)
                    where_filter = {
                        "$and": [
                            {"document_id": {"$eq": doc_id}},
                            {"section_name": {"$eq": section}},
                            {"user_id": {"$eq": user_id}}
                        ]
                    }
                    sec_chunks = vector_store.get_by_metadata(collection_name, where_filter)
                    
                    # Sort chunks deterministically by chunk_order
                    sec_chunks.sort(key=lambda x: x.get("metadata", {}).get("chunk_order", 0))
                    
                    # BOUND SECTION ASSEMBLY
                    # Limit to max chunks to prevent prompt explosion
                    sec_chunks = sec_chunks[:settings.SECTION_MAX_CHUNKS]
                    
                    merged_text = ""
                    for sc in sec_chunks:
                        text_to_add = sc["text"] + "\n\n"
                        if len(merged_text) + len(text_to_add) > settings.SECTION_MAX_CHARS:
                            remaining = settings.SECTION_MAX_CHARS - len(merged_text)
                            if remaining > 100:
                                merged_text += text_to_add[:remaining] + "...[section truncated]\n\n"
                            break
                        merged_text += text_to_add
                        
                    merged_text = merged_text.strip()
                    
                    # Create a single assembled chunk representing the whole section
                    assembled_chunk = {
                        "chunk_id": f"merged_{sec_key}",
                        "text": merged_text,
                        "metadata": meta, # Use the top chunk's metadata
                        "rerank_score": chunk.get("rerank_score", 0.0),
                        "similarity": chunk.get("similarity", 0.0)
                    }
                    assembled_results.append(assembled_chunk)
                    
                    for sc in sec_chunks:
                        seen_chunks.add(sc["chunk_id"])
                        
            else:
                if chunk_id not in seen_chunks:
                    seen_chunks.add(chunk_id)
                    assembled_results.append(chunk)
                    
        # Filter by threshold
        filtered_results = []
        for res in assembled_results:
            score = res.get("rerank_score", 0.0)
            # If the user has explicitly constrained the search to specific active documents,
            # they are highly likely asking an instructional or conversational QA query 
            # (e.g. "what do they want me to do in this task").
            # The MS MARCO CrossEncoder scores these poorly.
            # So, we bypass the strict semantic threshold and rely on top-k chunk limits.
            if (active_documents and len(active_documents) > 0) or score >= settings.RERANK_THRESHOLD:
                filtered_results.append(res)
            else:
                logger.debug(f"[Retrieval] Dropped chunk {res.get('chunk_id')} due to low score: {score}")

        # Maintain order based on rerank_score
        filtered_results.sort(key=lambda x: x.get("rerank_score", 0.0), reverse=True)
        final_results = filtered_results
        
        trace["Reranked_Chunks_Pre_Filter"] = assembled_results
        
        trace["Section_Expansion_ms"] = round((time.perf_counter() - t4) * 1000, 2)
        trace["Total_Retrieval_ms"] = trace["Query_Transformation_ms"] + trace["Vector_Search_ms"] + trace["RRF_Fusion_ms"] + trace["Cross_Encoder_ms"] + trace["Section_Expansion_ms"]
        
        # 5. Logging
        logger.info(f"[Retrieval] Query: {query}")
        logger.info(f"[Retrieval] Vector Hits: {len(vector_results)}")
        logger.info(f"[Retrieval] BM25 Hits: {len(bm25_results)}")
        logger.info(f"[Retrieval] RRF Merged Results: {len(merged_results)}")
        logger.info(f"[Retrieval] Reranked Chunks Above Threshold ({settings.RERANK_THRESHOLD}): {len(final_results)}")
        
        logger.info(f"Query Transformation : {trace['Query_Transformation_ms']} ms")
        logger.info(f"Vector/BM25 Search   : {trace['Vector_Search_ms']} ms")
        logger.info(f"RRF Fusion           : {trace['RRF_Fusion_ms']} ms")
        logger.info(f"Cross Encoder        : {trace['Cross_Encoder_ms']} ms")
        
        if final_results:
            top_doc = final_results[0].get('metadata', {}).get('filename', 'Unknown')
            top_score = final_results[0].get('rerank_score', 0.0)
            logger.info(f"[Retrieval] Top Document: {top_doc} (Score: {top_score})")
            
        trace["Top_Retrieved_Chunks"] = final_results
        
        return final_results, trace

    async def retrieve(self, query: str, user_id: str, workspace_id: str, collection_name: str = settings.DOCUMENT_COLLECTION, memory_context: str = "", active_documents: List[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        final_results, _ = await self.retrieve_with_trace(query, user_id, workspace_id, collection_name, memory_context, active_documents)
        return final_results

# Singleton instance
retrieval_service = RetrievalService()
