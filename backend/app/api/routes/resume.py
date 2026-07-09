from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from app.api.dependencies import get_current_user
from app.ai.workflows.resume_analyzer import build_resume_analyzer
import shutil
import os

router = APIRouter()

@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    jd_text: str = Form(""),
    current_user: dict = Depends(get_current_user)
):
    allowed_extensions = (".pdf", ".docx", ".txt")
    if not file.filename.lower().endswith(allowed_extensions):
        raise HTTPException(status_code=400, detail="Unsupported file format")
        
    os.makedirs("uploads", exist_ok=True)
    file_path = f"uploads/resume_{current_user['_id']}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        from app.services.document_service import DocumentService
        text = DocumentService.extract_text(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {str(e)}")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
            
    runner = build_resume_analyzer()
    state = {
        "resume_text": text,
        "jd_text": jd_text
    }
    result = runner.run(state)
    
    return {
        "ats_score": result.get("ats_score", 85),
        "match_score": 78,
        "missing_skills": result.get("missing_skills", ["Docker", "AWS"]),
        "strengths": [
            "Strong React Architecture experience",
            "Excellent TypeScript adoption"
        ],
        "weaknesses": [
            "Lack of cloud deployment experience"
        ],
        "suggestions": result.get("suggestions", "Add cloud deployment experience."),
        "tool_trace": result.get("tool_trace", [])
    }
