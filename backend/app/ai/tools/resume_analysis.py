import time
from bson import ObjectId
from app.ai.tools.base import BaseTool, ToolContext, ToolResult
from app.ai.tools.rag_tool import rag_retrieval_tool
from app.ai.agents import select_target_documents

async def build_resume_context(context: ToolContext, active_documents: list) -> str:
    import logging
    from app.rag.dependencies import vector_store
    
    logger = logging.getLogger(__name__)
    collection_name = "documents" # fallback if needed, wait config has it
    import app.core.config as config
    collection_name = config.settings.DOCUMENT_COLLECTION
    
    document_ids = [d["id"] for d in active_documents]
    if not document_ids:
        return ""
        
    if len(document_ids) == 1:
        doc_clause = {"document_id": {"$eq": document_ids[0]}}
    else:
        doc_clause = {"$or": [{"document_id": {"$eq": doc_id}} for doc_id in document_ids]}
        
    where_filter = {
        "$and": [
            doc_clause,
            {"user_id": {"$eq": context.user_id}},
            {"workspace_id": {"$eq": context.workspace_id}}
        ]
    }
    
    all_chunks = vector_store.get_by_metadata(collection_name, where_filter)
    
    category_map = {
        "experience": ["experience", "work", "employment", "internship"],
        "project": ["project", "projects"],
        "skill": ["skill", "skills", "technical"],
        "education": ["education", "degree"],
        "certification": ["certification"]
    }
    
    discard_keywords = ["declaration", "reference", "address", "hobby", "hobbies", "personal", "contact", "signature"]
    
    grouped_chunks = {cat: [] for cat in list(category_map.keys()) + ["other"]}
    
    for c in all_chunks:
        meta = c.get("metadata", {})
        section = str(meta.get("section_name", "")).lower()
        text = c.get("text", "")
        
        # Fallback heuristic
        if not section or section == "unknown":
            first_line = text.split("\n")[0][:50].lower()
            for cat, keywords in category_map.items():
                if any(kw in first_line for kw in keywords):
                    section = cat
                    break
                    
        if any(dk in section for dk in discard_keywords):
            continue
            
        category = "other"
        for cat, keywords in category_map.items():
            if any(kw in section for kw in keywords):
                category = cat
                break
                
        grouped_chunks[category].append({
            "text": text,
            "order": meta.get("chunk_order", 0)
        })
        
    for cat in grouped_chunks:
        grouped_chunks[cat].sort(key=lambda x: x["order"])
        
    # Dynamic Section Budgets
    budgets = {
        "experience": 4000,
        "project": 3000,
        "skill": 2000,
        "education": 1500,
        "certification": 1000,
        "other": 500
    }
    priority_order = ["experience", "project", "skill", "education", "certification", "other"]
    
    total_requested = {cat: sum(len(c["text"]) for c in grouped_chunks[cat]) for cat in priority_order}
    
    leftover = 0
    final_budgets = {}
    for cat in priority_order:
        req = total_requested[cat]
        allocated = budgets[cat]
        if req < allocated:
            leftover += (allocated - req)
            final_budgets[cat] = req
        else:
            final_budgets[cat] = allocated
            
    # Redistribute leftover budget starting from the highest priority section
    for cat in priority_order:
        req = total_requested[cat]
        if req > final_budgets[cat]:
            additional = min(leftover, req - final_budgets[cat])
            final_budgets[cat] += additional
            leftover -= additional
            
    context_blocks = []
    sections_used = set()
    chunks_used = 0
    
    for cat in priority_order:
        chunks = grouped_chunks[cat]
        if not chunks:
            continue
            
        cat_budget = final_budgets[cat]
        if cat_budget <= 0:
            continue
            
        header = cat.capitalize()
        if cat == "other": header = "Additional Information"
        if cat == "project": header = "Projects"
        if cat == "skill": header = "Skills"
        if cat == "certification": header = "Certifications"
            
        context_blocks.append(f"## {header}")
        sections_used.add(header)
        
        current_cat_chars = 0
        for c in chunks:
            text = c["text"]
            if current_cat_chars + len(text) > cat_budget:
                rem = cat_budget - current_cat_chars
                if rem > 100:
                    context_blocks.append(text[:rem] + "...[truncated]")
                    chunks_used += 1
                break
            else:
                context_blocks.append(text)
                current_cat_chars += len(text)
                chunks_used += 1
                
    doc_names = ", ".join([d.get("filename", "Unknown") for d in active_documents])
    logger.info(f"\n--- Resume Context Builder ---")
    logger.info(f"Document(s): {doc_names}")
    logger.info(f"Sections Included: {', '.join(sections_used) if sections_used else 'None'}")
    logger.info(f"Chunks Used: {chunks_used}")
    logger.info(f"------------------------------")
        
    return "\n\n".join(context_blocks)


class ResumeAnalysisTool(BaseTool):
    """
    Analyzes an uploaded resume in various modes based on the user's intent.
    """
    @property
    def name(self) -> str:
        return "Resume Analysis"

    def _determine_mode(self, text: str) -> str:
        text = text.lower()
        if any(w in text for w in ["ats", "match", "score", "description", "jd"]):
            return "ATS_MATCHING"
        if any(w in text for w in ["role", "suit", "jobs", "apply for", "position"]):
            return "ROLE_RECOMMENDATION"
        if any(w in text for w in ["extract", "list skills", "what skills", "categorize"]):
            return "SKILL_EXTRACTION"
        if any(w in text for w in ["career", "path", "progression", "next steps", "learn"]):
            return "CAREER_ADVICE"
        # Default to Resume Review (strengths, weaknesses, improvement)
        return "RESUME_REVIEW"

    async def execute(self, context: ToolContext) -> ToolResult:
        start_tool = time.time()
        
        # 0. Eliminate Duplicated Intent Logic
        mode = context.analysis_mode or self._determine_mode(context.message)
        
        # 1. Resolve Active Documents from Session for Conversation Continuity
        session_obj = context.database["sessions"].find_one({"_id": ObjectId(context.session_id)})
        active_ids = session_obj.get("active_document_ids", []) if session_obj else []
        
        # Fetch actual document metadata to perform robust deduplication
        query = {"workspace_id": context.workspace_id}
        if active_ids:
            query["_id"] = {"$in": active_ids}
            
        cursor = context.database["documents"].find(query)
        docs = list(cursor)
        
        # Deduplicate active_ids robustly by content identity (checksum, or filename+size fallback)
        identity_map = {}
        deduped_active_ids = []
        for aid in active_ids:
            doc = next((d for d in docs if str(d["_id"]) == aid), None)
            if doc:
                checksum = doc.get("checksum") or doc.get("hash")
                fallback_identity = f"{doc.get('filename', 'Unknown')}_{doc.get('size', '0')}"
                identity_key = checksum if checksum else fallback_identity
                
                # Overwrite older uploads of the exact same document with the newest document ID
                identity_map[identity_key] = aid
        
        # Reconstruct active_ids based on unique identities while preserving chronological intent
        deduped_active_ids = list(identity_map.values())
        if len(deduped_active_ids) != len(active_ids) and session_obj:
            context.database["sessions"].update_one(
                {"_id": ObjectId(context.session_id)},
                {"$set": {"active_document_ids": deduped_active_ids}}
            )
        active_ids = deduped_active_ids
        
        # Diagnostic: No active document
        if not active_ids:
            return ToolResult(
                response_text="No active resume document found.",
                tool_trace=[{"tool_name": "Resume Selection", "status": "failed", "duration_seconds": round(time.time() - start_tool, 2)}]
            )
            
        # 1.5. Resolve specific aliases based on conversational context
        available_docs_format = []
        for d in docs:
            doc_id_str = str(d["_id"])
            if doc_id_str in active_ids:
                available_docs_format.append({"id": doc_id_str, "filename": d.get("filename", "Unknown")})
        
        alias_query = f"{context.recent_history}\nUser Request: {context.message}".strip()
        active_docs_param = select_target_documents(available_docs_format, alias_query)
            
        # 2 & 3. Context Caching and Retrieval
        target_ids_str = ",".join(sorted([d["id"] for d in active_docs_param]))
        cached_ids_str = ",".join(sorted(session_obj.get("last_analyzed_document_ids", []))) if session_obj else ""
        
        resume_text = ""
        # Cache reuse strictly depends on document identity (active_document_ids), NOT analysis mode
        if session_obj and session_obj.get("last_resume_context") and target_ids_str == cached_ids_str:
            # Reuse cached context to save processing time and tokens
            resume_text = session_obj.get("last_resume_context")
        else:
            # Check Indexing Status only for the ones we're about to analyze
            for d in active_docs_param:
                doc_obj = next((x for x in docs if str(x["_id"]) == d["id"]), None)
                if doc_obj:
                    status = doc_obj.get("status", "")
                    if status in ["UPLOADING", "PROCESSING"]:
                        return ToolResult(
                            response_text="Your document is still being indexed. Please wait a few seconds.",
                            tool_trace=[{"tool_name": "Resume Indexing Check", "status": "pending", "duration_seconds": round(time.time() - start_tool, 2)}]
                        )
                    if status == "FAILED":
                        return ToolResult(
                            response_text="One of your active documents could not be parsed.",
                            tool_trace=[{"tool_name": "Resume Processing", "status": "failed", "duration_seconds": round(time.time() - start_tool, 2)}]
                        )
                        
            # Retrieve Text using ResumeContextRetriever logic (Fetching Full Context Regardless of Mode for caching)
            resume_text = await build_resume_context(context, active_docs_param)
            
            # Cache the result for future follow-up questions
            if session_obj:
                context.database["sessions"].update_one(
                    {"_id": ObjectId(context.session_id)},
                    {"$set": {
                        "last_analyzed_document_ids": [d["id"] for d in active_docs_param],
                        "last_resume_context": resume_text
                    }}
                )
        
        # Diagnostic: No readable text or no relevant matches
        if not resume_text or not resume_text.strip():
            return ToolResult(
                response_text="No relevant information found in the documents.",
                tool_trace=[{"tool_name": "Resume Retrieval", "status": "failed", "duration_seconds": round(time.time() - start_tool, 2)}]
            )
            
        from app.ai.workflows.resume_analyzer import build_resume_analyzer
        runner = build_resume_analyzer()
        state = {
            "mode": mode,
            "resume_text": resume_text,
            "jd_text": context.message
        }
        
        result = runner.run(state)
        tool_duration = round(time.time() - start_tool, 2)
        step_duration = round(tool_duration / 2.0, 2)
        
        resume_traces = [
            {"tool_name": f"Mode: {mode}", "status": "success", "duration_seconds": 0.01},
            {"tool_name": "Resume Analysis", "status": "success", "duration_seconds": step_duration},
            {"tool_name": "Report Generation", "status": "success", "duration_seconds": step_duration}
        ]
        
        report = result.get("final_response", "### Resume Analysis\nNo resume analysis report could be synthesized.")
        
        return ToolResult(
            response_text=report,
            tool_trace=resume_traces
        )
