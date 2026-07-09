import uuid
import os
import json
import re
import time
from app.ai.llm import call_llm
from app.ai.tools.base import BaseTool, ToolContext, ToolResult, ToolExecutionError

# Ensure output folder
os.makedirs("generated_files", exist_ok=True)

class DocumentGenerationTool(BaseTool):
    @property
    def name(self) -> str:
        return "Document Generation"

    def _generate_ai_content(self, query: str) -> str:
        prompt = f"""
        You are an AI document generation assistant.
        Generate clean, professional, detailed and well-structured content.

        USER REQUEST:
        {query}

        IMPORTANT RULES:
        - Use proper headings
        - Use sections and sub-sections
        - Keep formatting professional
        - Do NOT return markdown
        - Do NOT use *
        - Return plain formatted text only

        Example Format:

        INTRODUCTION

        This is introduction paragraph.

        PROJECT DETAILS

        This is project paragraph.

        CONCLUSION

        Final conclusion paragraph.
        """
        response = call_llm(prompt)
        return response.strip()

    def _clean_json_response(self, response: str) -> str:
        return (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

    def _generate_excel(self, query: str) -> dict:
        prompt = f"""
        Generate realistic tabular data for:
        {query}

        Return ONLY JSON array.

        Example:
        [
          {{
            "Name": "John",
            "Marks": 90
          }}
        ]
        """
        response = call_llm(prompt)
        response = self._clean_json_response(response)
        try:
            data = json.loads(response)
        except Exception as e:
            return {
                "status": "error",
                "message": f"JSON Parse Error: {str(e)}"
            }

        import pandas as pd
        df = pd.DataFrame(data)
        filename = f"{uuid.uuid4()}.xlsx"
        filepath = f"generated_files/{filename}"
        df.to_excel(filepath, index=False)

        return {
            "status": "success",
            "filename": filename,
            "file_url": f"http://localhost:8000/documents/{filename}"
        }

    def _is_heading(self, text: str) -> bool:
        text = text.strip()
        if len(text) > 80:
            return False
        if text.endswith("."):
            return False
        if text.isupper():
            return True
        words = text.split()
        capitalized = sum(1 for word in words if word[:1].isupper())
        if capitalized >= len(words) * 0.7:
            return True
        return False

    def _generate_word(self, query: str) -> dict:
        from docx import Document
        from docx.shared import Pt
        
        ai_content = self._generate_ai_content(query)
        filename = f"{uuid.uuid4()}.docx"
        filepath = f"generated_files/{filename}"
        
        doc = Document()
        lines = ai_content.split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if self._is_heading(line):
                heading = doc.add_heading(level=1)
                run = heading.add_run(line)
                run.bold = True
                run.font.size = Pt(16)
            elif line.startswith("-"):
                bullet = doc.add_paragraph(style="List Bullet")
                bullet.add_run(line.replace("-", "").strip())
            elif re.match(r"^\d+\.", line):
                numbered = doc.add_paragraph(style="List Number")
                numbered.add_run(line)
            else:
                para = doc.add_paragraph(line)
                para.style.font.size = Pt(12)
                
        doc.save(filepath)
        return {
            "status": "success",
            "filename": filename,
            "file_url": f"http://localhost:8000/documents/{filename}"
        }

    def _generate_pdf(self, query: str) -> dict:
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        
        ai_content = self._generate_ai_content(query)
        filename = f"{uuid.uuid4()}.pdf"
        filepath = f"generated_files/{filename}"
        
        pdf = SimpleDocTemplate(filepath)
        styles = getSampleStyleSheet()
        content = []
        
        sections = ai_content.split("\n")
        for section in sections:
            section = section.strip()
            if not section:
                continue
            if self._is_heading(section):
                content.append(Paragraph(f"<b>{section}</b>", styles['Heading1']))
                content.append(Spacer(1, 12))
            else:
                content.append(Paragraph(section, styles['BodyText']))
                content.append(Spacer(1, 8))
                
        pdf.build(content)
        return {
            "status": "success",
            "filename": filename,
            "file_url": f"http://localhost:8000/documents/{filename}"
        }

    async def execute(self, context: ToolContext) -> ToolResult:
        start_tool = time.time()
        
        query_lower = context.message.lower()
        if any(word in query_lower for word in ["excel", "spreadsheet", "sheet", "marksheet", "table"]):
            doc_result = self._generate_excel(context.message)
        elif any(word in query_lower for word in ["pdf", "report"]):
            doc_result = self._generate_pdf(context.message)
        elif any(word in query_lower for word in ["word", "docx", "document"]):
            doc_result = self._generate_word(context.message)
        else:
            doc_result = self._generate_word(context.message)
            
        tool_duration = round(time.time() - start_tool, 2)
        
        if doc_result.get("status") == "success":
            response_text = f"I have successfully generated the document. You can download it here: [Download Generated File]({doc_result['file_url']})"
        else:
            response_text = f"Failed to generate document: {doc_result.get('message', 'Unknown error')}"
            
        return ToolResult(
            response_text=response_text,
            tool_trace=[{
                "tool_name": self.name,
                "status": "success",
                "duration_seconds": tool_duration
            }]
        )
