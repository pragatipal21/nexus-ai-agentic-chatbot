import logging
import datetime
import json
from app.ai.llm import call_llm

logger = logging.getLogger(__name__)

class MemoryService:
    @staticmethod
    def retrieve_session_memory(database, session_id: str, user_id: str) -> str:
        """
        Retrieves the stored memory context for the session.
        """
        try:
            memory = database["memories"].find_one({"session_id": session_id, "user_id": str(user_id)})
            if memory:
                summary = memory.get("context_summary", "")
                facts_list = memory.get("extracted_facts", [])
                facts = "\n".join(facts_list)
                return f"Previous Context Summary:\n{summary}\n\nImportant Facts:\n{facts}"
        except Exception as e:
            logger.error(f"Error retrieving memory: {e}")
        return ""

    @staticmethod
    def update_session_memory(database, session_id: str, workspace_id: str, user_id: str, user_msg: str, assistant_msg: str):
        """
        Saves/updates the conversation memory and summarizes context using the LLM.
        """
        try:
            # Get existing memory
            existing = database["memories"].find_one({"session_id": session_id, "user_id": str(user_id)})
            existing_summary = existing.get("context_summary", "") if existing else ""
            existing_facts = existing.get("extracted_facts", []) if existing else []
            
            # LLM prompt to update context summary
            summary_prompt = f"""You are a conversation memory manager.
Update the summary of the conversation given the existing summary and the new exchange.

Existing Summary:
{existing_summary}

New Exchange:
USER: {user_msg}
ASSISTANT: {assistant_msg}

Produce a clean, concise summary of the conversation context so far.
Do not include any extra text.
"""
            new_summary = call_llm(summary_prompt, system_prompt="You are a helpful memory manager.").strip()
            
            # LLM prompt to extract facts/context
            facts_prompt = f"""Given the exchange, extract any new important facts or key constraints about the user or their workspace.
Existing facts:
{existing_facts}

New Exchange:
USER: {user_msg}
ASSISTANT: {assistant_msg}

Return a JSON array of string facts, e.g. ["User is learning FastAPI", "Workspace contains 3 PDF documents"].
Respond ONLY with the JSON array.
"""
            new_facts = existing_facts
            facts_res = call_llm(facts_prompt, system_prompt="You are a JSON generator.").strip()
            
            if facts_res.startswith("```json"):
                facts_res = facts_res[7:]
            if facts_res.startswith("```"):
                facts_res = facts_res[3:]
            if facts_res.endswith("```"):
                facts_res = facts_res[:-3]
                
            try:
                facts_list = json.loads(facts_res.strip())
                if isinstance(facts_list, list):
                    new_facts = list(set(existing_facts + [str(f) for f in facts_list]))
            except Exception:
                pass
                
            database["memories"].update_one(
                {"session_id": session_id, "user_id": str(user_id)},
                {
                    "$set": {
                        "workspace_id": workspace_id,
                        "context_summary": new_summary,
                        "extracted_facts": new_facts,
                        "last_updated": datetime.datetime.now(datetime.timezone.utc)
                    }
                },
                upsert=True
            )
        except Exception as e:
            logger.error(f"Error updating memory: {e}")
