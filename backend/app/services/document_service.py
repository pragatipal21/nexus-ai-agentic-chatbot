import pandas as pd
from pypdf import PdfReader
from docx import Document
from fastapi import UploadFile, HTTPException

class DocumentService:
    @staticmethod
    def validate_file(file: UploadFile) -> None:
        allowed_extensions = (".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls")
        if not file.filename.lower().endswith(allowed_extensions):
            raise HTTPException(status_code=400, detail="Unsupported file format.")
            
        # Basic size validation check could be added here by reading chunks

    @staticmethod
    def extract_text(file_path: str) -> str:
        if file_path.endswith(".pdf"):
            reader = PdfReader(file_path)
            return "\n".join(page.extract_text() for page in reader.pages if page.extract_text())
            
        elif file_path.endswith(".docx"):
            doc = Document(file_path)
            return "\n".join(para.text for para in doc.paragraphs)
            
        elif file_path.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
                
        elif file_path.endswith(".csv"):
            df = pd.read_csv(file_path)
            return df.to_string()
            
        elif file_path.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_path)
            return df.to_string()
            
        else:
            raise ValueError("Unsupported file format")
