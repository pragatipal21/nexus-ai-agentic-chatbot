from typing import List
from app.core.config import settings

class EmbeddingService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        # Load the model only once
        self.model_name = settings.EMBEDDING_MODEL
        self.model = None
        # We can implement an in-memory cache here to avoid re-embedding exact same texts
        self._cache = {}

    def _get_model(self):
        if self.model is None:
            import logging
            from sentence_transformers import SentenceTransformer
            logger = logging.getLogger(__name__)
            logger.info(f"Loading Embedding model {self.model_name}...")
            self.model = SentenceTransformer(self.model_name)
            logger.info("Embedding model loaded.")
        return self.model

    def generate_embedding(self, text: str) -> List[float]:
        if text in self._cache:
            return self._cache[text]
        
        # We convert to float to ensure serialization compatibility
        model = self._get_model()
        embedding = model.encode(text).tolist()
        self._cache[text] = embedding
        return embedding

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        # Check cache first
        results = []
        texts_to_embed = []
        indices_to_embed = []

        for i, text in enumerate(texts):
            if text in self._cache:
                results.append(self._cache[text])
            else:
                results.append(None) # Placeholder
                texts_to_embed.append(text)
                indices_to_embed.append(i)

        if texts_to_embed:
            model = self._get_model()
            embeddings = model.encode(texts_to_embed).tolist()
            for i, idx in enumerate(indices_to_embed):
                results[idx] = embeddings[i]
                self._cache[texts_to_embed[i]] = embeddings[i]

        return results

# Singleton instance
embedding_service = EmbeddingService()
