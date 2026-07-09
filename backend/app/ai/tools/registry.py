import logging
from typing import Dict
from app.ai.tools.base import BaseTool, ToolContext, ToolResult, ToolExecutionError

logger = logging.getLogger(__name__)

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        
    def register(self, intent: str, tool: BaseTool) -> None:
        """Registers a tool instance to handle a specific intent."""
        if intent in self._tools:
            raise ValueError(f"Tool '{intent}' is already registered.")
            
        self._tools[intent] = tool
        logger.info(f"Registered tool '{tool.name}' for intent '{intent}'")

    def get(self, intent: str) -> BaseTool:
        """Retrieves the tool registered for the intent. Raises ValueError if not found."""
        tool = self._tools.get(intent)
        if not tool:
            raise ValueError(f"No tool registered for intent '{intent}'")
        return tool

    async def execute(self, intent: str, context: ToolContext) -> ToolResult:
        """
        Fetches the tool for the given intent and executes it.
        Catches ToolExecutionError and returns a failed ToolResult.
        """
        try:
            tool = self.get(intent)
            # We await the tool execution since tools can be async (e.g. streaming, DB access)
            result = await tool.execute(context)
            return result
        except ToolExecutionError as e:
            logger.error(f"Tool execution failed for intent '{intent}': {e.message}")
            return ToolResult(
                status="failed",
                error_message=e.message,
                tool_trace=[{
                    "tool_name": getattr(e, "tool_name", "Unknown Tool"),
                    "status": "failed",
                    "error_code": e.error_code,
                    "message": e.message,
                    "duration_seconds": 0.1
                }]
            )
        except ValueError as e:
            logger.error(str(e))
            return ToolResult(
                status="failed",
                error_message="The requested action is not supported.",
                tool_trace=[{
                    "tool_name": "Tool Registry",
                    "status": "failed",
                    "error_code": "UNSUPPORTED_INTENT",
                    "message": "No tool registered for this action.",
                    "duration_seconds": 0.1
                }]
            )
        except Exception as e:
            logger.exception(f"Unexpected error executing tool for intent '{intent}': {str(e)}")
            return ToolResult(
                status="failed",
                error_message="An unexpected error occurred while processing your request.",
                tool_trace=[{
                    "tool_name": "System",
                    "status": "failed",
                    "error_code": "SYSTEM_ERROR",
                    "message": "Internal error during execution.",
                    "duration_seconds": 0.1
                }]
            )

