import logging
import os
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from app.core.config import settings
import uuid

logger = logging.getLogger(__name__)

@dataclass
class ExtractedBlock:
    text: str
    page_number: Optional[int] = None
    section_name: Optional[str] = None

class DocumentProcessor:
    def __init__(self):
        self.text_splitter = None

    def _get_splitter(self):
        if self.text_splitter is None:
            from langchain_text_splitters import RecursiveCharacterTextSplitter
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=int(settings.CHUNK_SIZE * settings.CHUNK_OVERLAP_PERCENT),
                length_function=len,
                is_separator_regex=False,
            )
        return self.text_splitter

    def validate_file(self, filename: str) -> None:
        allowed_extensions = (".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls")
        if not filename.lower().endswith(allowed_extensions):
            raise ValueError("Unsupported file format.")

    def process_file(self, file_path: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extracts text from file, chunks it, and attaches metadata.
        metadata must include: user_id, workspace_id, document_id, filename
        """
        self.validate_file(file_path)
        
        # Verify required metadata explicitly
        required_keys = {"user_id", "workspace_id", "document_id", "filename"}
        if not required_keys.issubset(metadata.keys()):
            missing = required_keys - set(metadata.keys())
            logger.error(f"Metadata missing required keys: {missing}")
            raise ValueError(f"Metadata missing required keys: {missing}")
            
        extracted_blocks = self._extract_text(file_path)
        total_chars = sum(len(b.text) for b in extracted_blocks)
        sample_text = extracted_blocks[0].text[:100] if extracted_blocks else ""
        
        logger.info(f"Blocks extracted: {len(extracted_blocks)}")
        logger.info(f"Characters extracted: {total_chars}")
        logger.info(f"Sample extracted text: {sample_text}...")
        
        chunks = []
        document_type = os.path.splitext(file_path)[1].lower().replace('.', '')
        chunk_order_index = 0
        
        for block in extracted_blocks:
            splitter = self._get_splitter()
            block_chunks = splitter.split_text(block.text)
            for chunk_text in block_chunks:
                page_part = str(block.page_number) if block.page_number is not None else "sec"
                chunk_id = f"{metadata['document_id']}_{page_part}_{uuid.uuid4().hex[:8]}"
                
                chunk_meta = {
                    "user_id": str(metadata["user_id"]),
                    "workspace_id": str(metadata["workspace_id"]),
                    "document_id": str(metadata["document_id"]),
                    "filename": str(metadata["filename"]),
                    "document_type": document_type,
                    "chunk_id": chunk_id,
                    "chunk_order": chunk_order_index,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                
                if block.page_number is not None:
                    chunk_meta["page_number"] = block.page_number
                if block.section_name is not None:
                    chunk_meta["section_name"] = block.section_name
                
                chunks.append({
                    "text": chunk_text,
                    "metadata": chunk_meta
                })
                chunk_order_index += 1
                
        logger.info(f"Chunk size limit: {settings.CHUNK_SIZE}")
        logger.info(f"Overlap limit: {int(settings.CHUNK_SIZE * settings.CHUNK_OVERLAP_PERCENT)}")
        logger.info(f"Number of chunks generated: {len(chunks)}")
        if chunks:
            logger.info(f"First chunk: {chunks[0]['text'][:50]}...")
            logger.info(f"Last chunk: {chunks[-1]['text'][:50]}...")
                
        return chunks

    def _extract_text(self, file_path: str) -> List[ExtractedBlock]:
        """
        Extracts text and returns a list of ExtractedBlock objects.
        """
        if file_path.endswith(".pdf"):
            import fitz
            doc = fitz.open(file_path)
            pages = []
            for i in range(len(doc)):
                page = doc[i]
                text = page.get_text()
                if text:
                    # Clean unnecessary whitespace
                    text = " ".join(text.split())
                    pages.append(ExtractedBlock(text=text, page_number=i + 1))
            return pages
            
        elif file_path.endswith(".docx"):
            from docx.document import Document as _Document
            from docx.oxml.text.paragraph import CT_P
            from docx.oxml.table import CT_Tbl
            from docx.table import _Cell, Table
            from docx.text.paragraph import Paragraph

            def iter_block_items(parent):
                if isinstance(parent, _Document):
                    parent_elm = parent.element.body
                elif isinstance(parent, _Cell):
                    parent_elm = parent._tc
                else:
                    return
                for child in parent_elm.iterchildren():
                    if isinstance(child, CT_P):
                        yield Paragraph(child, parent)
                    elif isinstance(child, CT_Tbl):
                        yield Table(child, parent)
            
            from docx import Document
            
            doc = Document(file_path)
            blocks = []
            current_section = "Document Start"
            current_text = []

            for block in iter_block_items(doc):
                if isinstance(block, Paragraph):
                    text = block.text.strip()
                    if block.style and block.style.name and block.style.name.startswith('Heading'):
                        if current_text:
                            blocks.append(ExtractedBlock(text="\n".join(current_text), section_name=current_section))
                            current_text = []
                        current_section = text if text else current_section
                    elif text:
                        current_text.append(text)
                elif isinstance(block, Table):
                    for row in block.rows:
                        row_text = " | ".join(cell.text.replace("\n", " ").strip() for cell in row.cells)
                        current_text.append("| " + row_text + " |")

            if current_text:
                blocks.append(ExtractedBlock(text="\n".join(current_text), section_name=current_section))
            
            return blocks
            
        elif file_path.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
                text = " ".join(text.split())
                return [ExtractedBlock(text=text)]
                
        elif file_path.endswith(".csv"):
            import pandas as pd
            df = pd.read_csv(file_path)
            text = df.to_string()
            return [ExtractedBlock(text=text)]
            
        elif file_path.endswith((".xlsx", ".xls")):
            import pandas as pd
            df = pd.read_excel(file_path)
            text = df.to_string()
            return [ExtractedBlock(text=text)]
            
        else:
            raise ValueError("Unsupported file format")

# Singleton instance
document_processor = DocumentProcessor()
