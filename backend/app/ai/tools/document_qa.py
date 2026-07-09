from app.ai.tools.base import BaseTool, ToolContext, ToolResult
from app.ai.llm import call_llm_stream
from app.rag.prompt_builder import prompt_builder

class DocumentQATool(BaseTool):
    """
    Synthesizes an answer using provided RAG context and sources.
    This tool assumes that retrieval has already been performed by the orchestrator.
    """
    @property
    def name(self) -> str:
        return "Document QA"

    async def execute(self, context: ToolContext) -> ToolResult:
        sys_prompt = "You are a professional assistant. Answer the user's question using the provided document context. Cite files by name."
        
        # Use PromptBuilder for validated prompt construction
        prompt = prompt_builder.build_system_prompt(
            system_prompt=sys_prompt,
            recent_conversation=context.recent_history,
            semantic_memory=context.memory_context,
            context_str=context.rag_context,
            user_question=context.message
        )
        
        stream_generator = call_llm_stream(prompt, system_prompt=sys_prompt)
        
        return ToolResult(
            stream_generator=stream_generator,
            sources=context.rag_sources
        )
