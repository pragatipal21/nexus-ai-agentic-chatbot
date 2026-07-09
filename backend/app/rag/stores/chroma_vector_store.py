from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
from app.rag.interfaces.vector_store import IVectorStore

class ChromaVectorStore(IVectorStore):
    def __init__(self):
        self.client = None
        self._collections = {}

    def _get_client(self):
        if self.client is None:
            import logging
            logger = logging.getLogger(__name__)
            logger.info("Initializing ChromaDB PersistentClient...")
            self.client = chromadb.PersistentClient(
                path=settings.CHROMA_DB_DIR,
                settings=ChromaSettings(anonymized_telemetry=False)
            )
            logger.info("ChromaDB PersistentClient initialized.")
        return self.client

    def _get_collection(self, name: str):
        client = self._get_client()
        if name not in self._collections:
            # We use cosine similarity space
            self._collections[name] = client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collections[name]

    def insert_chunks(self, collection_name: str, chunks: List[Dict[str, Any]], embeddings: List[List[float]]) -> None:
        if not chunks:
            return
            
        import logging
        logger = logging.getLogger(__name__)
            
        collection = self._get_collection(collection_name)
        
        # Verify metadata
        required_keys = {"user_id", "workspace_id", "document_id", "filename", "document_type", "chunk_id", "created_at"}
        optional_keys = {"page_number", "section_name"}
        for chunk in chunks:
            if not required_keys.issubset(chunk["metadata"].keys()):
                logger.error(f"Metadata mismatch before insertion. Expected at least: {required_keys}. Found: {chunk['metadata'].keys()}")
                raise ValueError("Metadata mismatch before insertion: Missing required keys")
        
        count_before = collection.count()
        
        ids = [chunk["metadata"]["chunk_id"] for chunk in chunks]
        metadatas = [chunk["metadata"] for chunk in chunks]
        documents = [chunk["text"] for chunk in chunks]
        
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents
        )
        
        count_after = collection.count()
        
        # Verification
        logger.info(f"Collection: {collection_name}")
        logger.info(f"Count Before: {count_before}")
        logger.info(f"Count After: {count_after}")
        logger.info(f"Inserted Chunks: {len(chunks)}")
        
        # Retrieve the first inserted chunk to verify
        if ids:
            verify_res = collection.get(ids=[ids[0]], include=["embeddings", "metadatas"])
            if verify_res and verify_res.get("embeddings") is not None and len(verify_res["embeddings"]) > 0:
                dim = len(verify_res["embeddings"][0])
                logger.info(f"Embedding Dimension: {dim}")
                if "user_id" in verify_res["metadatas"][0] and "workspace_id" in verify_res["metadatas"][0]:
                    logger.info("Metadata Verified: PASS")
                else:
                    logger.error("Metadata Verified: FAIL")
            else:
                logger.error("Failed to retrieve chunk for verification")

    def search(self, collection_name: str, query_embedding: List[float], user_id: str, workspace_id: str, top_k: int, active_document_ids: List[str] = None) -> List[Dict[str, Any]]:
        import logging
        logger = logging.getLogger(__name__)
        
        collection = self._get_collection(collection_name)
        
        # Strict filtering
        and_clauses = [
            {"user_id": {"$eq": user_id}},
            {"workspace_id": {"$eq": workspace_id}}
        ]
        
        if active_document_ids:
            if len(active_document_ids) == 1:
                and_clauses.append({"document_id": {"$eq": active_document_ids[0]}})
            else:
                and_clauses.append({"$or": [{"document_id": {"$eq": doc_id}} for doc_id in active_document_ids]})
                
        where_filter = {"$and": and_clauses}
        
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )
        
        output = []
        if results and results.get("ids") is not None and len(results["ids"]) > 0:
            for i in range(len(results["ids"][0])):
                meta = results["metadatas"][0][i]
                if "user_id" not in meta or "workspace_id" not in meta:
                    logger.error(f"Metadata mismatch during retrieval! Missing expected fields. Found keys: {meta.keys()}")
                    
                # Distance in chroma for cosine is 1 - cosine_similarity. So lower is better, similarity = 1 - distance
                similarity = 1.0 - results["distances"][0][i]
                output.append({
                    "chunk_id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": meta,
                    "similarity": similarity
                })
                
        return output

    def get_by_metadata(self, collection_name: str, where_filter: Dict[str, Any]) -> List[Dict[str, Any]]:
        collection = self._get_collection(collection_name)
        results = collection.get(
            where=where_filter,
            include=["documents", "metadatas"]
        )
        
        output = []
        if results and results.get("ids") is not None and len(results["ids"]) > 0:
            for i in range(len(results["ids"])):
                output.append({
                    "chunk_id": results["ids"][i],
                    "text": results["documents"][i],
                    "metadata": results["metadatas"][i]
                })
        return output

    def delete_by_document(self, collection_name: str, document_id: str, user_id: str) -> None:
        collection = self._get_collection(collection_name)
        collection.delete(
            where={
                "$and": [
                    {"document_id": {"$eq": document_id}},
                    {"user_id": {"$eq": user_id}}
                ]
            }
        )

    def check_duplicate(self, collection_name: str, embedding: List[float], user_id: str, threshold: float) -> Optional[Dict[str, Any]]:
        collection = self._get_collection(collection_name)
        
        results = collection.query(
            query_embeddings=[embedding],
            n_results=1,
            where={"user_id": {"$eq": user_id}},
            include=["metadatas", "distances"]
        )
        
        if results and results.get("ids") is not None and len(results["ids"]) > 0 and len(results["ids"][0]) > 0:
            similarity = 1.0 - results["distances"][0][0]
            if similarity >= threshold:
                return {
                    "chunk_id": results["ids"][0][0],
                    "metadata": results["metadatas"][0][0],
                    "similarity": similarity
                }
        return None

    def get_document_context(self, collection_name: str, document_ids: List[str], user_id: str, workspace_id: str, chunk_limit: int, strategy: str = "uniform") -> List[Dict[str, Any]]:
        collection = self._get_collection(collection_name)
        
        and_clauses = [
            {"user_id": {"$eq": user_id}},
            {"workspace_id": {"$eq": workspace_id}}
        ]
        
        if len(document_ids) == 1:
            and_clauses.append({"document_id": {"$eq": document_ids[0]}})
        else:
            and_clauses.append({"$or": [{"document_id": {"$eq": doc_id}} for doc_id in document_ids]})
            
        where_filter = {"$and": and_clauses}
        
        results = collection.get(
            where=where_filter,
            include=["documents", "metadatas"]
        )
        
        chunks = []
        if results and results.get("ids") is not None and len(results["ids"]) > 0:
            for i in range(len(results["ids"])):
                chunks.append({
                    "chunk_id": results["ids"][i],
                    "text": results["documents"][i],
                    "metadata": results["metadatas"][i]
                })
                
        # Sort chunks chronologically
        chunks.sort(key=lambda x: x.get("metadata", {}).get("chunk_order", 0))
        
        if len(chunks) <= chunk_limit:
            return chunks
            
        if strategy == "uniform":
            # Uniform sampling
            step = len(chunks) / chunk_limit
            sampled_chunks = []
            for i in range(chunk_limit):
                idx = int(i * step)
                if idx < len(chunks):
                    sampled_chunks.append(chunks[idx])
            return sampled_chunks
            
        # Default to first N chunks
        return chunks[:chunk_limit]
