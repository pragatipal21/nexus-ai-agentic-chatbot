from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, AsyncGenerator, Iterator

@dataclass
class ToolContext:
    # User Inputs
    message: str
    
    # Session Context
    session_id: str
    workspace_id: str
    user_id: str
    
    # Pre-computed Contexts (from Orchestrator)
    recent_history: str
    memory_context: str
    
    # Pre-computed RAG Context (from Orchestrator)
    rag_context: str = ""
    rag_sources: List[Dict[str, Any]] = field(default_factory=list)
    
    # Workflow State
    analysis_mode: Optional[str] = None
    
    # Data Access (Temporary for M6, replaced in M5)
    chunks_exist: bool = True
    database: Any = None


@dataclass
class ToolResult:
    # Final string response (used for non-streaming)
    response_text: str = ""
    
    # Generator for SSE Streaming (Yields string tokens)
    stream_generator: Optional[Iterator[str]] = None
    
    # Metadata for UI
    sources: List[Dict[str, Any]] = field(default_factory=list)
    
    # MUST remain 100% compatible with current frontend payloads
    tool_trace: List[Dict[str, Any]] = field(default_factory=list)
    
    # Error Handling
    status: str = "success"  # or "failed"
    error_message: Optional[str] = None


class ToolExecutionError(Exception):
    """Base exception for errors that occur during tool execution."""
    def __init__(self, message: str, error_code: str = "TOOL_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class BaseTool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """The name of the tool (used for logging and tracing)."""
        pass
        
    @abstractmethod
    async def execute(self, context: ToolContext) -> ToolResult:
        """Executes the tool and returns a standardized ToolResult."""
        pass
