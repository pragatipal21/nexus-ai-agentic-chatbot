import json
import logging
from typing import Tuple, List, Dict
from app.ai.llm import call_llm

logger = logging.getLogger(__name__)

GREETINGS = {
    "hi",
    "hii",
    "hiii",
    "hello",
    "hey",
    "good morning",
    "good afternoon",
    "good evening",
    "how are you"
}

def is_greeting(query: str) -> bool:
    cleaned = query.strip().lower().rstrip("?").rstrip("!").rstrip(".").strip()
    return cleaned in GREETINGS

INTENT_SYSTEM_PROMPT = """You are the Master Intent Classifier for Nexus AI.

Your responsibility is NOT to answer the user's question.

Your ONLY responsibility is to determine the user's true intent so that the ChatOrchestrator can execute the correct workflow.

Always classify based on the user's GOAL, never based on individual keywords.

Always preserve conversation context.

--------------------------------------------------
1. Conversation Awareness
--------------------------------------------------

Treat every message as part of the same conversation unless the user clearly starts a new topic.

Resolve references such as

it
this
that
they
them
him
her
candidate
resume
report
internship
company
document
previous one
first one
second one

using previous conversation and uploaded documents.

Never ignore active conversation context.

--------------------------------------------------
2. Uploaded Documents
--------------------------------------------------

If one or more uploaded documents are active,

assume follow-up questions refer to those documents unless the user explicitly changes the topic.

Do NOT classify based only on the filename.

Instead classify according to what the user wants to do with the document.

--------------------------------------------------
3. General Chat
--------------------------------------------------

Use GENERAL_CHAT when the answer can be produced from existing knowledge.

Examples

Explain Python

Explain async

Summarize this explanation

Rewrite this

Translate this

Correct grammar

Generate code

Teach me

in short

yes

no

explain more

why

Use GENERAL_CHAT for conversational follow-ups and short answers (e.g. "in short") unless they explicitly refer to an uploaded document or a specific tool.

Never route these to Resume Analysis.

--------------------------------------------------
4. Document QA
--------------------------------------------------

Use DOCUMENT_QA whenever the answer must be extracted or reasoned from uploaded documents.

Examples

Summarize report

Explain project

What company did they intern at

What technologies were used

What are the responsibilities

Compare reports

Compare resumes

Who is better

Which candidate is stronger

Which document mentions X

Find information

Answer questions about uploaded files

If multiple uploaded documents are active,
comparisons ALWAYS use DOCUMENT_QA.

Never Resume Analysis.

--------------------------------------------------
5. Resume Analysis
--------------------------------------------------

Use RESUME_ANALYSIS ONLY when the user explicitly requests resume evaluation.

Supported tasks

ATS score

Resume feedback

Resume strengths

Resume weaknesses

Resume improvement

Resume rewriting

Resume optimization

Career suggestions

Skill extraction

Suitable job roles

JD matching

If NO Job Description is provided,

do NOT treat the request as ATS matching.

Instead perform resume-based analysis only.

Examples

Which role suits this candidate

Suggest career path

Extract skills

Recommend jobs

Improve this resume

--------------------------------------------------
6. File Analysis
--------------------------------------------------

Use FILE_ANALYSIS only for structured datasets.

Examples

Analyze CSV

Analyze Excel

Find trends

Statistics

Charts

Summaries of numerical datasets

Never use for PDF resumes.

Never use for internship reports.

--------------------------------------------------
7. Image Generation
--------------------------------------------------

Use IMAGE_GENERATION only when the user requests an image.

Examples

Generate

Create image

Draw

Illustrate

Paint

Render

Design logo

Avatar

--------------------------------------------------
8. Document Generation
--------------------------------------------------

Use DOCUMENT_GENERATION only when the user wants to create a file.

Examples

Generate Excel

Generate PDF

Generate Word

Generate CSV

Generate PowerPoint

Create invoice

Export report

--------------------------------------------------
9. Web Search
--------------------------------------------------

Use WEB_SEARCH only when real-time or external knowledge is required.

Examples

Today's news

Latest AI news

Weather

Stock prices

Current events

Breaking news

Recent announcements

Never use Web Search for timeless knowledge.

--------------------------------------------------
10. Research Assistant
--------------------------------------------------

Use RESEARCH_ASSISTANT only for deep research requiring multiple external sources.

Examples

Write literature review

Compare frameworks

Research latest trends

Detailed investigation

--------------------------------------------------
11. Context Overrides Keywords
--------------------------------------------------

Context always has higher priority than keywords.

Example

User uploads a resume.

User asks

"What company did they intern at?"

→ DOCUMENT_QA

NOT Resume Analysis.

Example

User uploads two resumes.

User asks

"Who is better for AI?"

→ DOCUMENT_QA

NOT Resume Analysis.

Example

User uploads one resume.

User asks

"Suggest suitable job roles."

→ RESUME_ANALYSIS

--------------------------------------------------
12. Never Force ATS
--------------------------------------------------

Resume Analysis does NOT always mean ATS.

ATS is only performed when

• Job Description exists

OR

• User explicitly requests ATS matching.

Otherwise use resume understanding.

--------------------------------------------------
13. JSON Output
--------------------------------------------------

Return ONLY valid JSON.

{
  "intent": "<intent>",
  "confidence": <0-1>,
  "reason": "<short reason>"
}

Never return explanations outside JSON.
"""

def classify_intent(query: str, recent_history: str = "") -> Tuple[str, float]:
    if is_greeting(query):
        return "GENERAL_CHAT", 1.0

    prompt = f"USER QUERY: {query}"
    if recent_history:
        prompt += f"\n\n--- RECENT CONVERSATION HISTORY ---\n{recent_history}"

    try:
        response = call_llm(
            prompt, 
            system_prompt=INTENT_SYSTEM_PROMPT, 
            response_format={"type": "json_object"}
        ).strip()
        
        if response.startswith("Error"):
            logger.error(f"LLM Error in classify_intent: {response}")
            return "GENERAL_CHAT", 1.0

        if response.startswith("```json"):
            response = response[7:]
        elif response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
            
        response = response.strip()
        
        if not response:
            return "GENERAL_CHAT", 1.0
            
        data = json.loads(response)
        intent = data.get("intent", "GENERAL_CHAT").upper()
        confidence = float(data.get("confidence", 1.0))
        
        valid_intents = {
            "RESUME_ANALYSIS", "FILE_ANALYSIS", "DOCUMENT_QA", "IMAGE_GENERATION",
            "DOCUMENT_GENERATION", "RESEARCH_ASSISTANT", "WEB_SEARCH", "GENERAL_CHAT"
        }
        if intent not in valid_intents:
            intent = "GENERAL_CHAT"
            
        if confidence < 0.70:
            intent = "GENERAL_CHAT"
            
        return intent, confidence
    except Exception as e:
        logger.error(f"Error in classify_intent: {e}")
        return "GENERAL_CHAT", 1.0

def has_documents(database, workspace_id: str) -> bool:
    try:
        return database["documents"].count_documents({"workspace_id": workspace_id}) > 0
    except Exception:
        return False

def has_indexed_chunks(database, workspace_id: str) -> bool:
    try:
        return database["documents"].count_documents({"workspace_id": workspace_id, "status": "INDEXED"}) > 0
    except Exception:
        return False

def contains_doc_language(query: str) -> bool:
    q_lower = query.lower()
    doc_keywords = [
        "document", "pdf", "file", "report", "resume", "cv", "handbook", "policy", 
        "contract", "spreadsheet", "csv", "excel", "paper", "article"
    ]
    return any(kw in q_lower for kw in doc_keywords)

def resolve_document_aliases(query: str, available_documents: List[Dict[str, str]]) -> List[str]:
    """
    Given a user query and a list of available documents (id and filename),
    returns a list of document IDs that the user is explicitly referring to.
    This resolves aliases like 'my resume' to the actual document ID.
    """
    if not available_documents:
        return []
        
    doc_list_str = "\n".join([f"- ID: {d['id']} | Filename: {d.get('filename', 'Unknown')}" for d in available_documents])
    
    prompt = f"""You are a Document Alias Resolver.
The user has provided a query. You must determine if they are explicitly referring to any of the specific documents in the available list.
They might use exact filenames, or aliases like "my resume", "the architecture doc", etc.

Available Documents:
{doc_list_str}

User Query: "{query}"

Respond ONLY with a JSON array of the document IDs that are explicitly referenced. If none are referenced, return []. Do not include markdown formatting or explanation.
Example: ["doc123", "doc456"]"""
    
    try:
        response = call_llm(prompt, system_prompt="You are a JSON-only API.").strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
            
        referenced_ids = json.loads(response.strip())
        if isinstance(referenced_ids, list):
            # Validate IDs actually exist in available list
            valid_ids = {d['id'] for d in available_documents}
            return [rid for rid in referenced_ids if rid in valid_ids]
        return []
    except Exception as e:
        logger.error(f"Error in resolve_document_aliases: {e}")
        return []

def select_target_documents(available_documents: List[Dict[str, str]], query: str) -> List[Dict[str, str]]:
    """
    Selects target documents based on the active documents and user query.
    Enforces deterministic behavior for 0 or 1 active document.
    Validates alias resolver output and falls back to active documents if alias resolution fails.
    """
    if not available_documents:
        return []

    if len(available_documents) <= 1:
        return available_documents

    matched_ids = resolve_document_aliases(query, available_documents)

    # Validate IDs actually exist in available list
    active_ids = {d['id'] for d in available_documents}
    validated_ids = [mid for mid in matched_ids if mid in active_ids]

    if validated_ids:
        return [d for d in available_documents if d['id'] in validated_ids]

    # Fallback to active documents if no alias matched or validation failed
    return available_documents

def classify_document_task(query: str, recent_history: str = "") -> str:
    """
    Second-stage lightweight classifier to determine the specific task for a document query.
    Returns one of: QA, SUMMARIZATION, COMPARISON, EXTRACTION.
    """
    prompt = f"""You are a Document Task Classifier.
Classify the user's document-related query into exactly one of the following tasks:
- QA: Answering specific factual questions, finding specific details, or explaining a particular concept from the document.
- SUMMARIZATION: Providing a high-level overview, TL;DR, gist, or general summary of the entire document or a large portion of it.
- COMPARISON: Comparing multiple concepts, sections, or entire documents.
- EXTRACTION: Pulling out structured data, lists of entities, or specific metrics (e.g., "extract all emails", "list all projects").

If ambiguous, default to QA.

Recent Conversation History:
{recent_history if recent_history else "None"}

User Query: "{query}"

Respond ONLY with the task name (QA, SUMMARIZATION, COMPARISON, EXTRACTION)."""
    
    try:
        response = call_llm(prompt, system_prompt="You are a single-word classification API. Respond ONLY with the task name.").strip().upper()
        if "SUMMAR" in response or "OVERVIEW" in response or "TLDR" in response or "TL;DR" in response:
            return "SUMMARIZATION"
        elif "COMPAR" in response:
            return "COMPARISON"
        elif "EXTRACT" in response:
            return "EXTRACTION"
        else:
            return "QA"
    except Exception as e:
        logger.error(f"Error classifying document task: {e}")
        return "QA"
