import os
import json
import numpy as np
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
from app.core.config import settings

class BM25Store:
    def __init__(self):
        self.indices: Dict[str, BM25Okapi] = {}
        self.chunk_maps: Dict[str, List[Dict[str, Any]]] = {}
        self._nltk_downloaded = False
        
    def _ensure_nltk(self):
        if not self._nltk_downloaded:
            import nltk
            import logging
            logger = logging.getLogger(__name__)
            try:
                nltk.data.find('tokenizers/punkt')
            except LookupError:
                logger.info("Downloading NLTK punkt...")
                nltk.download('punkt', quiet=True)
                
            try:
                nltk.data.find('tokenizers/punkt_tab')
            except LookupError:
                logger.info("Downloading NLTK punkt_tab...")
                nltk.download('punkt_tab', quiet=True)
            self._nltk_downloaded = True

    def _tokenize(self, text: str) -> List[str]:
        self._ensure_nltk()
        from nltk.tokenize import word_tokenize
        return word_tokenize(text.lower())
        
    def build_index(self, workspace_id: str, chunks: List[Dict[str, Any]]) -> None:
        """
        Builds a BM25 index for a specific workspace.
        """
        if not chunks:
            if workspace_id in self.indices:
                del self.indices[workspace_id]
                del self.chunk_maps[workspace_id]
            return
            
        tokenized_corpus = [self._tokenize(chunk["text"]) for chunk in chunks]
        bm25 = BM25Okapi(tokenized_corpus, k1=settings.BM25_K1, b=settings.BM25_B)
        
        self.indices[workspace_id] = bm25
        self.chunk_maps[workspace_id] = chunks
        
    def search(self, workspace_id: str, query: str, top_k: int, active_document_ids: List[str] = None) -> List[Dict[str, Any]]:
        """
        Searches the BM25 index for the workspace.
        """
        if workspace_id not in self.indices:
            return []
            
        bm25 = self.indices[workspace_id]
        chunks = self.chunk_maps[workspace_id]
        
        tokenized_query = self._tokenize(query)
        scores = bm25.get_scores(tokenized_query)
        
        # Get top k indices
        top_n = np.argsort(scores)[::-1]
        
        results = []
        for idx in top_n:
            if len(results) >= top_k:
                break
                
            if scores[idx] > 0:
                chunk = chunks[idx]
                if active_document_ids and chunk["metadata"].get("document_id") not in active_document_ids:
                    continue
                    
                results.append({
                    "chunk_id": chunk["metadata"]["chunk_id"],
                    "text": chunk["text"],
                    "metadata": chunk["metadata"],
                    "bm25_score": scores[idx]
                })
                
        return results

# Singleton instance
bm25_store = BM25Store()
