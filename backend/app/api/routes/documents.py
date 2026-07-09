import logging
import os
import shutil
import datetime
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from app.api.dependencies import get_current_user, get_db
from app.rag.document_processor import document_processor
from app.rag.embedding_service import embedding_service
from app.rag.dependencies import vector_store
from app.rag.bm25_store import bm25_store
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

def process_document_background(file_path: str, metadata: dict, collection_name: str, database):
    try:
        logger.info(f"Background processing started for {metadata['document_id']}")
        # 1. Chunk document
        chunks = document_processor.process_file(file_path, metadata)
        
        if not chunks:
            logger.warning("No chunks generated. Text extraction may be empty.")
            raise ValueError("Extraction returned empty text.")
            
        # 2. Generate embeddings
        texts = [c["text"] for c in chunks]
        embeddings = embedding_service.generate_embeddings(texts)
        
        # 3. Bypass duplicate check. 
        # Deduplication causes chunks for newly uploaded documents to be discarded if an identical 
        # document was uploaded previously. Since retrieval filters by the new document_id, this 
        # resulted in 0 searchable chunks for the new document.
        filtered_chunks = chunks
        filtered_embeddings = embeddings
        
        # 4. Insert into Vector Store
        if filtered_chunks:
            vector_store.insert_chunks(collection_name, filtered_chunks, filtered_embeddings)
            
        # 5. Rebuild BM25 Index for the Workspace
        workspace_id = metadata["workspace_id"]
        existing_chunks = bm25_store.chunk_maps.get(workspace_id, [])
        existing_chunks.extend(filtered_chunks)
        bm25_store.build_index(workspace_id, existing_chunks)
        
        # Update MongoDB status
        database["documents"].update_one(
            {"_id": metadata["document_id"]},
            {"$set": {"status": "INDEXED"}}
        )
        logger.info(f"Document {metadata['document_id']} successfully INDEXED.")

    except Exception as e:
        logger.error(f"Background processing failed: {e}")
        database["documents"].update_one(
            {"_id": metadata["document_id"]},
            {"$set": {"status": "FAILED", "error": str(e)}}
        )
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    workspace_id: str = Form(...),
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    database = Depends(get_db)
):
    try:
        document_processor.validate_file(file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    os.makedirs("uploads", exist_ok=True)
    doc_id = str(uuid.uuid4())
    file_path = f"uploads/doc_{workspace_id}_{doc_id}_{file.filename}"
    
    import hashlib
    
    file_size = 0
    sha256_hash = hashlib.sha256()
    with open(file_path, "wb") as buffer:
        while chunk := file.file.read(8192):
            file_size += len(chunk)
            sha256_hash.update(chunk)
            buffer.write(chunk)
            
    checksum = sha256_hash.hexdigest()
        
    try:
        # Store initial metadata in MongoDB (Application Data)
        doc_record = {
            "_id": doc_id,
            "workspace_id": workspace_id,
            "filename": file.filename,
            "size": file_size,
            "checksum": checksum,
            "user_id": current_user["_id"],
            "status": "UPLOADING",
            "timestamp": datetime.datetime.now(datetime.timezone.utc)
        }
        database["documents"].insert_one(doc_record)
        
        logger.info("Document uploaded")
        logger.info(f"Document ID: {doc_id}")
        logger.info(f"Workspace ID: {workspace_id}")
        logger.info(f"User ID: {current_user['_id']}")
        logger.info(f"Filename: {file.filename}")
        
        metadata = {
            "user_id": str(current_user["_id"]),
            "workspace_id": workspace_id,
            "document_id": doc_id,
            "filename": file.filename
        }
        
        database["documents"].update_one({"_id": doc_id}, {"$set": {"status": "PROCESSING"}})
        
        # Dispatch background task for chunking, embedding, vector store, and BM25
        background_tasks.add_task(
            process_document_background, 
            file_path, 
            metadata, 
            settings.DOCUMENT_COLLECTION,
            database
        )
        
        return {
            "status": "success",
            "document_id": doc_id,
            "filename": file.filename,
            "message": "Document uploaded and processing started."
        }
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to initiate document processing: {str(e)}")

from fastapi.responses import FileResponse

@router.get("/download/image/{filename}")
async def download_image(filename: str):
    file_path = os.path.join("images", filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path=file_path, filename=filename, media_type="image/png")
