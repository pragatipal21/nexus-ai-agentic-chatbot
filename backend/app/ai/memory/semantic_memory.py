import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from groq import AsyncGroq
from app.core.config import settings
from app.rag.embedding_service import embedding_service
from app.rag.dependencies import vector_store

class SemanticMemory:
    def __init__(self):
        self.groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.collection_name = settings.MEMORY_COLLECTION

    async def extract_and_store_facts(self, user_id: str, workspace_id: str, user_message: str) -> None:
        """
        Uses Groq LLM to extract long-term facts from a user message.
        Ignores greetings, temporary conversations, and general chit-chat.
        Generates embeddings for extracted facts and stores them in ChromaDB.
        Implements duplicate detection.
        """
        system_prompt = (
            "You are a semantic memory extraction agent. Analyze the following user message "
            "and extract any long-term, factual statements about the user or their preferences. "
            "Examples: 'User likes Python', 'User prefers concise answers', 'User lives in New York'. "
            "Ignore all greetings, pleasantries, questions, temporary context, or general chit-chat. "
            "If no facts are present, output 'NONE'. "
            "Otherwise, output the facts one per line, with no bullets or introductory text."
        )

        try:
            response = await self.groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                model=settings.GROQ_MODEL_FAST,
                temperature=0.1,
                max_tokens=150
            )
            content = response.choices[0].message.content.strip()
            if content == "NONE" or not content:
                return

            facts = [line.strip() for line in content.split("\n") if line.strip() and not line.startswith("-")]

            if not facts:
                return

            embeddings = embedding_service.generate_embeddings(facts)

            chunks_to_insert = []
            final_embeddings = []

            for i, fact_text in enumerate(facts):
                emb = embeddings[i]
                
                # Check duplicate
                duplicate = vector_store.check_duplicate(
                    collection_name=self.collection_name,
                    embedding=emb,
                    user_id=user_id,
                    threshold=settings.SIMILARITY_THRESHOLD
                )
                
                if duplicate:
                    # Update existing memory (in our naive implementation, we might just skip to avoid duplicates,
                    # or we could delete the old and insert new. For simplicity, we just skip it if it's identical)
                    continue

                chunk_id = f"mem_{uuid.uuid4().hex}"
                metadata = {
                    "user_id": str(user_id),
                    "workspace_id": str(workspace_id),
                    "document_id": "memory",
                    "filename": "semantic_memory",
                    "page_number": 1,
                    "chunk_id": chunk_id,
                    "memory_type": "fact",
                    "source": "chat",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }

                chunks_to_insert.append({
                    "text": fact_text,
                    "metadata": metadata
                })
                final_embeddings.append(emb)

            if chunks_to_insert:
                vector_store.insert_chunks(
                    collection_name=self.collection_name,
                    chunks=chunks_to_insert,
                    embeddings=final_embeddings
                )
                
        except Exception as e:
            print(f"Fact extraction failed: {e}")

    async def retrieve_relevant_memory(self, user_id: str, workspace_id: str, query: str, top_k: int = 3) -> str:
        """
        Retrieves relevant memories based on the query.
        """
        emb = embedding_service.generate_embedding(query)
        results = vector_store.search(
            collection_name=self.collection_name,
            query_embedding=emb,
            user_id=user_id,
            workspace_id=workspace_id,
            top_k=top_k
        )
        
        if not results:
            return ""
            
        facts = [res["text"] for res in results]
        return "\n".join(facts)

# Singleton
semantic_memory = SemanticMemory()
