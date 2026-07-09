from typing import List, Dict, Any, Union
from app.core.config import settings

class CrossEncoderService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CrossEncoderService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.model = None

    def _get_model(self):
        if self.model is None:
            import logging
            from sentence_transformers import CrossEncoder as SentenceTransformerCrossEncoder
            logger = logging.getLogger(__name__)
            logger.info("Loading CrossEncoder model...")
            self.model = SentenceTransformerCrossEncoder(settings.CROSS_ENCODER_MODEL)
            logger.info("CrossEncoder model loaded.")
        return self.model

    def rerank(self, query_or_queries: Union[str, List[str]], chunks: List[Dict[str, Any]], top_k: int) -> List[Dict[str, Any]]:
        if not chunks:
            return []
            
        if isinstance(query_or_queries, str):
            queries = [query_or_queries]
        else:
            queries = query_or_queries
            
        pairs = []
        for q in queries:
            for chunk in chunks:
                pairs.append([q, chunk["text"]])
                
        model = self._get_model()
        scores = model.predict(pairs)
        
        # Add max score to chunks (MaxSim across queries)
        num_chunks = len(chunks)
        for i, chunk in enumerate(chunks):
            chunk_scores = [float(scores[j * num_chunks + i]) for j in range(len(queries))]
            chunk["rerank_score"] = max(chunk_scores)
            
        # Sort by rerank_score descending
        chunks.sort(key=lambda x: x["rerank_score"], reverse=True)
        
        return chunks[:top_k]

# Singleton instance
cross_encoder = CrossEncoderService()
