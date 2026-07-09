import logging
from app.ai.llm import call_llm

logger = logging.getLogger(__name__)

from app.ai.tools.base import BaseTool, ToolContext, ToolResult
import time

class FileAnalysisTool(BaseTool):
    @property
    def name(self) -> str:
        return "FileAnalysisTool"
        
    async def execute(self, context: ToolContext) -> ToolResult:
        start_time = time.time()
        
        # Find files in workspace
        cursor = context.database["documents"].find({"workspace_id": context.workspace_id})
        files = list(cursor)
        
        if not files:
            duration = round(time.time() - start_time, 2)
            return ToolResult(
                response_text="Please upload a document first.",
                tool_trace=[{"tool_name": "File Analysis", "status": "success", "duration_seconds": duration}]
            )

        # Look for tabular files first (CSV, Excel)
        tabular_files = [f for f in files if f["filename"].lower().endswith((".csv", ".xlsx", ".xls"))]
        target_file = tabular_files[0] if tabular_files else files[0]
        
        file_name = target_file["filename"]
        content = target_file.get("text", "")
        
        # Cap content to prevent token overflow
        truncated_content = content[:15000]
        
        prompt = f"""You are a senior data analyst.
You are given the contents of an uploaded file: '{file_name}'

File Content Snippet/Full:
{truncated_content}

User Request: {context.message}

Perform the requested data analysis.
Rules:
- Generate detailed insights and statistics.
- Format results cleanly using markdown tables and structured lists.
- If visual charts are requested, represent them using text-based formats (e.g., ascii/markdown bar charts using block elements like '█').
"""
        try:
            response = call_llm(prompt)
            result_text = f"### Data Analysis Report: {file_name}\n\n{response}"
            duration = round(time.time() - start_time, 2)
            return ToolResult(
                response_text=result_text,
                tool_trace=[{"tool_name": "File Analysis", "status": "success", "duration_seconds": duration}]
            )
        except Exception as e:
            logger.error(f"Error in FileAnalysisTool: {e}")
            duration = round(time.time() - start_time, 2)
            return ToolResult(
                response_text=f"Error analyzing data for file {file_name}: {str(e)}",
                tool_trace=[{"tool_name": "File Analysis", "status": "error", "duration_seconds": duration}]
            )

