import os
import logging
import time
from typing import Dict, Any, Tuple
from app.ai.tools.base import BaseTool, ToolContext, ToolResult, ToolExecutionError
from app.ai.llm import call_llm_stream
from app.domain.exceptions import (
    WebSearchConfigurationError,
    WebSearchAuthenticationError,
    WebSearchTimeoutError,
    WebSearchUnavailableError,
    WebSearchNoResultsError,
    WebSearchError
)

logger = logging.getLogger(__name__)

class WebSearchBaseTool(BaseTool):
    """Base class providing shared Tavily search execution for web tools."""
    
    def _execute_search(self, query: str) -> Tuple[str, list]:
        """Returns (context_str, sources). Raises ToolExecutionError on failure."""
        from app.core.config import settings
        api_key = settings.TAVILY_API_KEY
        if not api_key:
            raise ToolExecutionError("Web search is currently unconfigured or unavailable.", "CONFIG_ERROR")

        from tavily import TavilyClient
        from tavily.errors import MissingAPIKeyError, InvalidAPIKeyError, UsageLimitExceededError
        from httpx import HTTPStatusError, RequestError
        
        client = TavilyClient(api_key=api_key)
        
        try:
            response = client.search(
                query,
                search_depth="basic",
                max_results=3,
                include_answer=True
            )
        except (MissingAPIKeyError, InvalidAPIKeyError) as e:
            raise ToolExecutionError(f"Authentication failed.", "AUTH_ERROR")
        except UsageLimitExceededError as e:
            raise ToolExecutionError(f"Live search is temporarily unavailable.", "SEARCH_FAILED")
        except HTTPStatusError as e:
            raise ToolExecutionError(f"Live search is temporarily unavailable.", "SEARCH_FAILED")
        except RequestError as e:
            raise ToolExecutionError(f"Live search is temporarily unavailable.", "SEARCH_FAILED")
        except Exception as e:
            raise ToolExecutionError(f"An unexpected web search error occurred.", "SEARCH_FAILED")

        sources = []
        for result in response.get("results", []):
            sources.append({
                "title": result.get("title", "Source"),
                "url": result.get("url", "")
            })

        answer = response.get("answer")
        if answer:
            return answer, sources
            
        results = response.get("results", [])
        if not results:
            raise ToolExecutionError("I couldn't find any live results for that query.", "NO_RESULTS")
            
        snippets = []
        for i, r in enumerate(results):
            title = r.get("title", "Unknown")
            url = r.get("url", "Unknown")
            content = r.get("content", "")
            snippets.append(f"[Source {i+1}]: {title} ({url})\n{content}")
            
        return "\n\n".join(snippets), sources


class WebSearchTool(WebSearchBaseTool):
    @property
    def name(self) -> str:
        return "Web Search"
        
    async def execute(self, context: ToolContext) -> ToolResult:
        start_tool = time.time()
        trace_list = []
        
        try:
            context_str, sources = self._execute_search(context.message)
            tool_duration = round(time.time() - start_tool, 2)
            trace_list.append({"tool_name": "Web Search", "status": "success", "duration_seconds": tool_duration})
        except ToolExecutionError as e:
            tool_duration = 0.1
            logger.error(f"Web search failed: {e.message}")
            trace_list.append({
                "tool_name": "Web Search", 
                "status": "failed", 
                "error_code": e.error_code,
                "message": e.message,
                "duration_seconds": tool_duration
            })
            sources = []
            context_str = "Offline search fallback."
            human_msg = e.message
            
            # For fallback, we yield the warning directly into the stream generator
            # so both streaming and non-streaming modes capture it seamlessly.
            def fallback_generator():
                yield f"{human_msg} Answering using my existing knowledge.\n\n"
                
                start_syn = time.time()
                prompt = f"USER: {context.message}\nASSISTANT:"
                if context.memory_context:
                    prompt = f"Memory Context:\n{context.memory_context}\n\nUSER: {context.message}\nASSISTANT:"
                    
                for token in call_llm_stream(prompt):
                    yield token
                
                # We can't inject a trace after the generator yields without returning it inside the payload,
                # but chats.py orchestrator handles the LLM Synthesis trace for M6 since we didn't extract it entirely.
                # Actually, the user asked us to leave the LLM Synthesis in the tool for M6 but keep it temporary.
                # So we just yield the text.
            
            return ToolResult(
                stream_generator=fallback_generator(),
                sources=[],
                tool_trace=trace_list,
                status="success" # Fallback succeeds
            )

        source_meta = "\n".join([f"[{i+1}] {s['title']} - {s['url']}" for i, s in enumerate(sources)])
        sys_prompt = (
            "You are a helpful assistant. Answer the user's question using only the provided search results. "
            "Do not include internal headers in your final response. "
            "Cite the sources accurately using [1], [2], etc. based on the metadata provided. "
            "Do not invent or hallucinate source names, URLs, or reference numbers. "
            "Only use the references that are explicitly listed in the context."
        )
        
        prompt = (
            f"{sys_prompt}\n\n"
            f"--- Search Results Context ---\n{context_str}\n\n"
            f"--- Available Sources for Citation ---\n{source_meta}\n\n"
            f"User Question: {context.message}\n"
        )
        if context.memory_context:
            prompt = (
                f"Memory Context:\n{context.memory_context}\n\n"
                f"{prompt}"
            )
            
        def synthesis_generator():
            for token in call_llm_stream(prompt, system_prompt="You are a helpful assistant."):
                yield token
                
        return ToolResult(
            stream_generator=synthesis_generator(),
            sources=sources,
            tool_trace=trace_list,
            status="success"
        )


class ResearchAssistantTool(WebSearchBaseTool):
    @property
    def name(self) -> str:
        return "Research Assistant"
        
    async def execute(self, context: ToolContext) -> ToolResult:
        start_tool = time.time()
        trace_list = []
        
        try:
            context_str, sources = self._execute_search(context.message)
            tool_duration = round(time.time() - start_tool, 2)
            trace_list.append({"tool_name": "Research Collection", "status": "success", "duration_seconds": tool_duration})
        except ToolExecutionError as e:
            tool_duration = 0.1
            logger.error(f"Research collection failed: {e.message}")
            trace_list.append({
                "tool_name": "Research Collection", 
                "status": "failed", 
                "error_code": e.error_code,
                "message": e.message,
                "duration_seconds": tool_duration
            })
            sources = []
            context_str = "Offline search fallback."
            human_msg = e.message
            
            def fallback_generator():
                yield f"{human_msg} Answering using my existing knowledge.\n\n"
                
                prompt = f"USER: {context.message}\nASSISTANT:"
                if context.memory_context:
                    prompt = f"Memory Context:\n{context.memory_context}\n\nUSER: {context.message}\nASSISTANT:"
                    
                for token in call_llm_stream(prompt):
                    yield token
                    
            return ToolResult(
                stream_generator=fallback_generator(),
                sources=[],
                tool_trace=trace_list,
                status="success"
            )

        source_meta = "\n".join([f"[{i+1}] {s['title']} - {s['url']}" for i, s in enumerate(sources)])
        sys_prompt = (
            "You are an expert research assistant. Answer the user's question using only the provided search results. "
            "Do not include internal headers in your final response. "
            "Cite the sources accurately using [1], [2], etc. based on the metadata provided. "
            "Do not invent or hallucinate source names, URLs, or reference numbers. "
            "Only use the references that are explicitly listed in the context."
        )
        
        prompt = (
            f"{sys_prompt}\n\n"
            f"--- Search Results Context ---\n{context_str}\n\n"
            f"--- Available Sources for Citation ---\n{source_meta}\n\n"
            f"User Question: {context.message}\n"
        )
        if context.memory_context:
            prompt = (
                f"Memory Context:\n{context.memory_context}\n\n"
                f"{prompt}"
            )
            
        def synthesis_generator():
            for token in call_llm_stream(prompt, system_prompt="You are an expert research assistant."):
                yield token
                
        return ToolResult(
            stream_generator=synthesis_generator(),
            sources=sources,
            tool_trace=trace_list,
            status="success"
        )
