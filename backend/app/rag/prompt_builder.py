from typing import List, Dict, Any

class PromptBuilder:
    def _determine_style(self, user_question: str) -> str:
        q_lower = user_question.lower()
        if "simply" in q_lower or "beginner" in q_lower or "simple" in q_lower:
            return "Beginner-friendly explanation (use analogies and simple, accessible language)"
        if "deep" in q_lower or "detail" in q_lower or "comprehensive" in q_lower:
            return "Long, deep, educational explanation (cover all nuances comprehensively)"
        if "teach" in q_lower or "tutorial" in q_lower or "step-by-step" in q_lower or "step by step" in q_lower:
            return "Tutorial style (guide the user step-by-step as an expert instructor)"
        if "summarize" in q_lower or "summary" in q_lower or "brief" in q_lower:
            return "Concise summary (high-level overview without getting bogged down in minute details)"
        return "Medium-length explanation (clear, educational, and naturally conversational)"

    def build_system_prompt(
        self,
        system_prompt: str,
        recent_conversation: str,
        semantic_memory: str,
        context_str: str,
        user_question: str
    ) -> str:
        """
        Merges System Prompt, Recent Conversation, Semantic Memory, Retrieved Context, and User Question.
        Produces an optimized, dynamic prompt for Groq and validates it.
        """
        style_instruction = self._determine_style(user_question)
        
        prompt = f"{system_prompt}\n\n"
        prompt += "CRITICAL BEHAVIOR AND STYLE CONSTRAINTS:\n"

        if context_str:
            prompt += (
                "- You are an expert teacher and conversational AI assistant. You have already read the user's documents.\n"
                "- Speak naturally to the user, as if you possess this knowledge inherently.\n"
                f"- REQUIRED RESPONSE STYLE: {style_instruction}\n"
                "- Explain concepts naturally, teach instead of just answering, and expand on important ideas.\n"
                "- Use structured formatting (headings, bullet points) and examples whenever they help clarify complex topics.\n"
                "- If referring to documents, cite the filename naturally (e.g., 'In Nexus_v2.docx, it mentions...').\n"
            )
        else:
            prompt += (
                "- You are an expert conversational AI assistant.\n"
                "- Speak naturally to the user.\n"
                f"- REQUIRED RESPONSE STYLE: {style_instruction}\n"
                "- Answer directly and concisely. Do NOT include unnecessary educational filler, introductions, meta-text (like 'Conclusion'), or conversational fluff.\n"
                "- NEVER comment on topic shifts, previous conversation structure, or point out that the user asked a new question.\n"
                "- NEVER reference or claim access to documents, previous sessions, or files unless they are explicitly provided in the prompt context.\n"
                "- NEVER invent or hallucinate document names.\n"
            )
            
        prompt += (
            "- **NEVER** mention any backend or system terminology. The user must NOT know about implementation details.\n"
            "- FORBIDDEN WORDS: chunks, vectors, embeddings, reranker, metadata, retrieved context, XML, JSON prompt, retrieval pipeline, vector search, search results.\n"
            "- NEVER use phrases like 'According to the retrieved context...', 'Based on the provided chunks...', 'The retrieved document says...', 'The vector search found...', etc.\n\n"
        )
        
        if semantic_memory:
            prompt += "--- User Preferences & Memory ---\n"
            prompt += f"{semantic_memory}\n\n"
            
        if context_str:
            prompt += "--- Document Content ---\n"
            prompt += f"{context_str}\n\n"
                
        if recent_conversation:
            prompt += "--- Recent Conversation History ---\n"
            prompt += f"{recent_conversation}\n\n"
            
        prompt += f"User Question: {user_question}\n"
        
        self.validate_prompt(prompt, context_str, recent_conversation, semantic_memory, user_question)
        
        return prompt

    def validate_prompt(self, prompt: str, context_str: str, recent_conversation: str, semantic_memory: str, user_question: str) -> None:
        import logging
        logger = logging.getLogger(__name__)
        
        if context_str and "--- Document Content ---" not in prompt:
            logger.warning("Prompt Validation Failed: Context provided but not found in prompt.")
        
        if semantic_memory and "--- User Preferences & Memory ---" not in prompt:
            logger.warning("Prompt Validation Failed: Memory provided but not found in prompt.")
            
        if recent_conversation and "--- Recent Conversation History ---" not in prompt:
            logger.warning("Prompt Validation Failed: History provided but not found in prompt.")
            
        if user_question not in prompt:
            logger.warning("Prompt Validation Failed: User question not found in prompt.")

# Singleton instance
prompt_builder = PromptBuilder()
