import json
import datetime
import time
import logging
from bson import ObjectId
from typing import AsyncGenerator, Dict, Any, List, Tuple

from app.ai.llm import call_llm_stream, call_llm
from app.ai.tools.rag_tool import rag_retrieval_tool, summarization_retrieval_tool
from app.ai.agents import (
    classify_intent,
    classify_document_task,
    is_greeting,
    select_target_documents,
    has_indexed_chunks
)
from app.services.memory_service import MemoryService
from app.ai.tools.registry import ToolRegistry
from app.ai.tools.image_generator import ImageGenerationTool
from app.ai.tools.document_generator import DocumentGenerationTool
from app.ai.tools.web_search import WebSearchTool, ResearchAssistantTool
from app.ai.tools.document_qa import DocumentQATool
from app.ai.tools.resume_analysis import ResumeAnalysisTool
from app.ai.tools.data_analysis import FileAnalysisTool
from app.ai.tools.base import ToolContext

logger = logging.getLogger(__name__)

# Initialize Tool Registry as a class attribute or singleton for the orchestrator
_tool_registry = ToolRegistry()
_tool_registry.register("IMAGE_GENERATION", ImageGenerationTool())
_tool_registry.register("DOCUMENT_GENERATION", DocumentGenerationTool())
_tool_registry.register("WEB_SEARCH", WebSearchTool())
_tool_registry.register("RESEARCH_ASSISTANT", ResearchAssistantTool())
_tool_registry.register("DOCUMENT_QA", DocumentQATool())
_tool_registry.register("RESUME_ANALYSIS", ResumeAnalysisTool())
_tool_registry.register("FILE_ANALYSIS", FileAnalysisTool())

GREETING_RESPONSE_TEXT = "Hello! How can I help you today?"

class ChatOrchestrator:
    def __init__(self, database: Any, session_id: str, user_id: str, workspace_id: str):
        self.database = database
        self.session_id = session_id
        self.user_id = user_id
        self.workspace_id = workspace_id
        self.session_obj = self.database["sessions"].find_one({"_id": ObjectId(self.session_id), "user_id": self.user_id})

    def _resolve_active_documents(self, request_message: str, request_active_document_ids: List[str] = None) -> List[Dict[str, str]]:
        current_active_ids = self.session_obj.get("active_document_ids", []) if self.session_obj else []
        
        import re
        # Auto-detect attached files from UI prepended text
        attached_filenames = re.findall(r'I have attached a file named "([^"]+)"', request_message)
        if attached_filenames:
            for fname in attached_filenames:
                doc = self.database["documents"].find_one({
                    "workspace_id": self.workspace_id,
                    "filename": fname
                }, sort=[("timestamp", -1)])
                if doc and str(doc["_id"]) not in current_active_ids:
                    current_active_ids.append(str(doc["_id"]))
                    
        if request_active_document_ids:
            # Union of existing and new documents to maintain session continuity
            new_ids = [doc_id for doc_id in request_active_document_ids if doc_id not in current_active_ids]
            if new_ids:
                current_active_ids.extend(new_ids)
                
        if self.session_obj:
            self.database["sessions"].update_one(
                {"_id": self.session_obj["_id"]},
                {"$set": {"active_document_ids": current_active_ids}}
            )
                    
        if not current_active_ids:
            return []
            
        # Fetch metadata ONLY for documents currently active in this session
        active_workspace_docs = list(self.database["documents"].find({
            "workspace_id": self.workspace_id,
            "_id": {"$in": current_active_ids}
        }))
        
        session_doc_dicts = [{"id": str(d["_id"]), "filename": d.get("filename", "Unknown Document")} for d in active_workspace_docs]
        
        return select_target_documents(session_doc_dicts, request_message)

    def _save_user_message(self, message: str) -> str:
        inserted_msg = self.database["messages"].insert_one({
            "session_id": self.session_id,
            "role": "user",
            "content": message,
            "timestamp": datetime.datetime.now(datetime.timezone.utc)
        })
        return str(inserted_msg.inserted_id)
        
    def _save_assistant_message(self, response_text: str, sources: list, trace_list: list):
        self.database["messages"].insert_one({
            "session_id": self.session_id,
            "role": "assistant",
            "content": response_text,
            "sources": sources,
            "tool_trace": trace_list,
            "timestamp": datetime.datetime.now(datetime.timezone.utc)
        })

    def _update_session_title(self, message: str):
        count = self.database["messages"].count_documents({"session_id": self.session_id})
        if count <= 2:
            title = message[:30] + ("..." if len(message) > 30 else "")
            self.database["sessions"].update_one(
                {"_id": ObjectId(self.session_id)},
                {"$set": {"title": title}}
            )

    async def execute_non_stream(self, request_message: str, request_active_document_ids: List[str] = None) -> Dict[str, Any]:
        trace_list = []
        
        # 1. Greeting Detection layer
        if is_greeting(request_message):
            trace_list = [
                {"tool_name": "Intent Classification", "status": "success", "duration_seconds": 0.01},
                {"tool_name": "Greeting Response", "status": "success", "duration_seconds": 0.01}
            ]
            response_text = GREETING_RESPONSE_TEXT
            sources = []
            self._save_user_message(request_message)
            self._save_assistant_message(response_text, sources, trace_list)
            self._update_session_title(request_message)
            return {"message": response_text, "sources": sources, "tool_trace": trace_list}

        self._save_user_message(request_message)
        
        # Active documents
        active_documents = self._resolve_active_documents(request_message, request_active_document_ids)

        # Retrieve memory context
        memory_context = MemoryService.retrieve_session_memory(self.database, self.session_id, self.user_id)
        
        chunks_exist = has_indexed_chunks(self.database, self.workspace_id)
        rag_result = None
        sources = []
        response_text = ""
        context_str = ""
        
        start_time = time.time()
        
        recent_msgs = list(self.database["messages"].find({"session_id": self.session_id}).sort("timestamp", -1).limit(6))
        recent_msgs.reverse()
        history_msgs = [m for m in recent_msgs if m["role"] != "user" or m["content"] != request_message]
        recent_history = "\n".join([f"{m.get('role', 'unknown').upper()}: {m.get('content', '')}" for m in history_msgs])
        
        intent, confidence = classify_intent(request_message, recent_history)
        classification_duration = round(time.time() - start_time, 2)
        trace_list.append({"tool_name": "Intent Classification", "status": "success", "duration_seconds": classification_duration})
        
        if intent in ("DOCUMENT_QA", "GENERAL_CHAT"):
            if chunks_exist and len(active_documents) > 0:
                doc_task = classify_document_task(request_message, recent_history)
                start_tool = time.time()
                
                if doc_task == "SUMMARIZATION":
                    rag_result = await summarization_retrieval_tool(self.workspace_id, self.user_id, active_documents)
                    retrieval_duration = round(time.time() - start_tool, 2)
                    trace_list.append({"tool_name": "Summarization Retrieval", "status": "success", "duration_seconds": retrieval_duration})
                else:
                    rag_result = await rag_retrieval_tool(request_message, self.workspace_id, self.user_id, memory_context, active_documents)
                    retrieval_duration = round(time.time() - start_tool, 2)
                    trace_list.append({"tool_name": "Hybrid Retrieval", "status": "success", "duration_seconds": retrieval_duration})
                
                if rag_result and len(rag_result.get("sources", [])) > 0:
                    intent = "DOCUMENT_QA"
                    sources = rag_result["sources"]
                    context_str = rag_result["context"]
                else:
                    intent = "GENERAL_CHAT"

        try:
            if intent == "DOCUMENT_QA" and not chunks_exist:
                response_text = "I'm still processing your uploaded document. This usually takes a few seconds. Once indexing is complete, I'll answer questions about it."
            elif intent in ("IMAGE_GENERATION", "DOCUMENT_GENERATION", "WEB_SEARCH", "RESEARCH_ASSISTANT", "DOCUMENT_QA", "RESUME_ANALYSIS", "FILE_ANALYSIS"):
                t_context = ToolContext(
                    message=request_message,
                    session_id=self.session_id,
                    workspace_id=self.workspace_id,
                    user_id=self.user_id,
                    recent_history=recent_history,
                    memory_context=memory_context,
                    rag_context=context_str,
                    rag_sources=sources,
                    chunks_exist=chunks_exist,
                    database=self.database
                )
                result = await _tool_registry.execute(intent, t_context)
                
                if result.stream_generator:
                    start_syn = time.time()
                    raw_response_text = "".join(list(result.stream_generator))
                    syn_duration = round(time.time() - start_syn, 2)
                    
                    syn_name = "Research Synthesis" if intent == "RESEARCH_ASSISTANT" else "LLM Synthesis"
                    trace_list.append({"tool_name": syn_name, "status": "success", "duration_seconds": syn_duration})
                    
                    if result.sources:
                        from app.utils.sanitizer import sanitize_response
                        response_text = sanitize_response(raw_response_text, max_valid_source_index=len(result.sources))
                    else:
                        response_text = raw_response_text
                else:
                    response_text = result.response_text
                    
                sources = result.sources
                if result.tool_trace:
                    for trace in result.tool_trace:
                        trace_list.append(trace)
                
            else: # GENERAL_CHAT
                start_llm = time.time()
                from app.rag.prompt_builder import prompt_builder
                if context_str:
                    sys_prompt = "You are a professional assistant. Answer the user's question using the provided document context if relevant."
                else:
                    sys_prompt = "You are a professional assistant. Answer the user's question clearly and concisely."
                    
                prompt = prompt_builder.build_system_prompt(
                    system_prompt=sys_prompt,
                    recent_conversation=recent_history,
                    semantic_memory=memory_context,
                    context_str=context_str,
                    user_question=request_message
                )
                response_text = call_llm(prompt, system_prompt=sys_prompt)
                llm_duration = round(time.time() - start_llm, 2)
                trace_list.append({"tool_name": "LLM Response", "status": "success", "duration_seconds": llm_duration})
                
        except Exception as exc:
            logger.exception("Error running tool workflow")
            response_text = "The requested tool is temporarily unavailable.\n\nPlease try again later or ask another question."
            sources = []
            
        MemoryService.update_session_memory(
            self.database,
            session_id=self.session_id,
            workspace_id=self.workspace_id,
            user_id=self.user_id,
            user_msg=request_message,
            assistant_msg=response_text
        )

        self._save_assistant_message(response_text, sources, trace_list)
        self._update_session_title(request_message)
        
        return {
            "message": response_text,
            "sources": sources,
            "tool_trace": trace_list
        }

    async def execute_stream(self, request_message: str, request_active_document_ids: List[str] = None) -> AsyncGenerator:
        user_msg_id_str = self._save_user_message(request_message)
        user_msg_id = ObjectId(user_msg_id_str)
        
        active_documents = self._resolve_active_documents(request_message, request_active_document_ids)
        trace_list = []
        
        # 1. Greeting Detection
        if is_greeting(request_message):
            trace_list = [
                {"tool_name": "Intent Classification", "status": "success", "duration_seconds": 0.01},
                {"tool_name": "Greeting Response", "status": "success", "duration_seconds": 0.01}
            ]
            yield f"data: {json.dumps({'type': 'tool_trace', 'trace': trace_list})}\n\n"
            
            for word in GREETING_RESPONSE_TEXT.split(" "):
                yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
                time.sleep(0.01)
                
            self._save_assistant_message(GREETING_RESPONSE_TEXT, [], trace_list)
            self._update_session_title(request_message)
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        memory_context = MemoryService.retrieve_session_memory(self.database, self.session_id, self.user_id)

        pending_docs = self.database["documents"].count_documents({"workspace_id": self.workspace_id, "status": {"$in": ["UPLOADING", "PROCESSING"]}}) > 0
        chunks_exist = has_indexed_chunks(self.database, self.workspace_id)
        
        if pending_docs:
            resp = "I'm still processing your uploaded document. This usually takes a few seconds. Once indexing is complete, I'll answer questions about it."
            yield f"data: {json.dumps({'type': 'token', 'text': resp})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return
            
        rag_result = None
        sources = []
        tokens = []
        context_str = ""
        
        try:
            start_time = time.perf_counter()
            
            recent_msgs = list(self.database["messages"].find({"session_id": self.session_id, "_id": {"$ne": user_msg_id}}).sort("timestamp", -1).limit(6))
            recent_msgs.reverse()
            recent_history = "\n".join([f"{m.get('role', 'unknown').upper()}: {m.get('content', '')}" for m in recent_msgs])
            
            intent, confidence = classify_intent(request_message, recent_history)
            classification_duration = round((time.perf_counter() - start_time) * 1000, 2)
            
            trace_list.append({"tool_name": "Intent Classification", "status": "success", "duration_ms": classification_duration})
            yield f"data: {json.dumps({'type': 'tool_trace', 'trace': [{'tool_name': 'Intent Classification', 'status': 'success', 'duration_ms': classification_duration}]})}\n\n"
            
            if intent in ("GENERAL_CHAT", "DOCUMENT_QA"):
                if chunks_exist and len(active_documents) > 0:
                    doc_task = classify_document_task(request_message, recent_history)
                    start_tool = time.perf_counter()
                    
                    if doc_task == "SUMMARIZATION":
                        rag_result = await summarization_retrieval_tool(self.workspace_id, self.user_id, active_documents)
                        retrieval_duration = round((time.perf_counter() - start_tool) * 1000, 2)
                        trace_list.append({"tool_name": "Summarization Retrieval", "status": "success", "duration_ms": retrieval_duration})
                        yield f"data: {json.dumps({'type': 'tool_trace', 'trace': [{'tool_name': 'Summarization Retrieval', 'status': 'success', 'duration_ms': retrieval_duration}]})}\n\n"
                    else:
                        rag_result = await rag_retrieval_tool(request_message, self.workspace_id, self.user_id, memory_context, active_documents)
                        retrieval_duration = round((time.perf_counter() - start_tool) * 1000, 2)
                        trace_list.append({"tool_name": "Hybrid Retrieval", "status": "success", "duration_ms": retrieval_duration})
                        yield f"data: {json.dumps({'type': 'tool_trace', 'trace': [{'tool_name': 'Hybrid Retrieval', 'status': 'success', 'duration_ms': retrieval_duration}]})}\n\n"
                    
                    if rag_result and len(rag_result.get("sources", [])) > 0:
                        intent = "DOCUMENT_QA"
                        sources = rag_result["sources"]
                        context_str = rag_result["context"]
                    else:
                        intent = "GENERAL_CHAT"

            if intent == "DOCUMENT_QA" and not chunks_exist:
                resp = "I'm still processing your uploaded document. This usually takes a few seconds. Once indexing is complete, I'll answer questions about it."
                tokens.append(resp)
                yield f"data: {json.dumps({'type': 'token', 'text': resp})}\n\n"
            elif intent in ("IMAGE_GENERATION", "DOCUMENT_GENERATION", "WEB_SEARCH", "RESEARCH_ASSISTANT", "DOCUMENT_QA", "RESUME_ANALYSIS", "FILE_ANALYSIS"):
                t_context = ToolContext(
                    message=request_message,
                    session_id=self.session_id,
                    workspace_id=self.workspace_id,
                    user_id=self.user_id,
                    recent_history=recent_history,
                    memory_context=memory_context,
                    rag_context=context_str,
                    rag_sources=sources,
                    chunks_exist=chunks_exist,
                    database=self.database
                )
                result = await _tool_registry.execute(intent, t_context)
                
                if result.tool_trace:
                    for trace in result.tool_trace:
                        yield f"data: {json.dumps({'type': 'tool_trace', 'trace': [trace]})}\n\n"
                        trace_list.append(trace)
                
                if result.sources:
                    yield f"data: {json.dumps({'type': 'sources', 'sources': result.sources})}\n\n"
                    sources = result.sources
                
                if result.stream_generator:
                    start_syn = time.time()
                    for token in result.stream_generator:
                        tokens.append(token)
                        yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"
                        
                    syn_duration = round(time.time() - start_syn, 2)
                    syn_name = "Research Synthesis" if intent == "RESEARCH_ASSISTANT" else "LLM Synthesis"
                    
                    yield f"data: {json.dumps({'type': 'tool_trace', 'trace': [{'tool_name': syn_name, 'status': 'success', 'duration_seconds': syn_duration}]})}\n\n"
                    trace_list.append({"tool_name": syn_name, "status": "success", "duration_seconds": syn_duration})
                else:
                    response_text = result.response_text
                    for word in response_text.split(" "):
                        tokens.append(word + " ")
                        yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
                        time.sleep(0.02)
                
            else: # GENERAL_CHAT
                start_llm = time.time()
                from app.rag.prompt_builder import prompt_builder
                sys_prompt = "You are a professional assistant. Answer the user's question clearly and concisely."
                prompt = prompt_builder.build_system_prompt(
                    system_prompt=sys_prompt,
                    recent_conversation=recent_history,
                    semantic_memory=memory_context,
                    context_str="",
                    user_question=request_message
                )
                
                stream_generator = call_llm_stream(prompt, system_prompt=sys_prompt)
                for token in stream_generator:
                    tokens.append(token)
                    yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"
                    
                llm_duration = round(time.time() - start_llm, 2)
                yield f"data: {json.dumps({'type': 'tool_trace', 'trace': [{'tool_name': 'LLM Response', 'status': 'success', 'duration_seconds': llm_duration}]})}\n\n"
                trace_list.append({"tool_name": "LLM Response", "status": "success", "duration_seconds": llm_duration})
                
        except Exception as exc:
            logger.exception("Error in stream event_generator")
            err_msg = "The requested tool is temporarily unavailable.\n\nPlease try again later or ask another question."
            tokens = [err_msg]
            yield f"data: {json.dumps({'type': 'token', 'text': err_msg})}\n\n"
            sources = []
            
        full_response = "".join(tokens)
        MemoryService.update_session_memory(
            self.database,
            session_id=self.session_id,
            workspace_id=self.workspace_id,
            user_id=self.user_id,
            user_msg=request_message,
            assistant_msg=full_response
        )

        self._save_assistant_message(full_response, sources, trace_list)
        self._update_session_title(request_message)
        
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
