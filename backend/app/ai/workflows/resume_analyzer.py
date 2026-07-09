import json
from typing import Dict, Any
from app.ai.workflows.runner import SequentialWorkflowRunner
from app.ai.llm import call_llm

def dynamic_analysis_step(state: Dict[str, Any]) -> Dict[str, Any]:
    import app.core.config as config
    resume_text = state.get("resume_text", "")
    jd_text = state.get("jd_text", "")
    mode = state.get("mode", "RESUME_REVIEW")
    
    if not resume_text:
        return {"final_response": "No resume text found to analyze."}

    # Truncate resume context only once immediately before prompt construction to respect safe limits
    limit = config.settings.RESUME_CONTEXT_MAX_CHARS
    resume_text = resume_text[:limit]

    # Base prompt for the LLM based on the mode
    if mode == "ATS_MATCHING":
        system_prompt = "You are an ATS simulator. Analyze the resume against the provided Job Description."
        prompt = (
            f"Given this resume:\n{resume_text}\n\n"
            f"And this Job Description or request:\n{jd_text}\n\n"
            "Calculate an ATS match score (0-100), identify missing skills, and give brief suggestions. "
            "Output ONLY a valid JSON object with exactly these keys: 'ats_score' (int), 'missing_skills' (list of strings), 'suggestions' (string)."
        )
    elif mode == "ROLE_RECOMMENDATION":
        system_prompt = "You are an expert career counselor. Do NOT generate ATS scores or missing skills."
        prompt = (
            f"Analyze this resume:\n{resume_text}\n\n"
            "Infer and suggest suitable job roles based on the candidate's skills, projects, education, and experience. "
            "Provide your response in clear Markdown formatting with bullet points and brief explanations for each role."
        )
    elif mode == "SKILL_EXTRACTION":
        system_prompt = "You are a precise resume parser. Extract and categorize skills."
        prompt = (
            f"Extract skills from this resume:\n{resume_text}\n\n"
            "Categorize them into exactly these groups (if applicable): Languages, Frameworks, AI/ML, Databases, Tools, Cloud, and Soft Skills. "
            "Provide the output in clean Markdown formatting, using bullet points for each category."
        )
    elif mode == "CAREER_ADVICE":
        system_prompt = "You are a career mentor. Provide actionable advice for career progression."
        prompt = (
            f"Based on this resume:\n{resume_text}\n\n"
            f"User request: {jd_text}\n\n"
            "Recommend next learning steps and career progression. Keep it actionable and formatted in Markdown."
        )
    else: # RESUME_REVIEW
        system_prompt = "You are a professional resume reviewer."
        prompt = (
            f"Review this resume:\n{resume_text}\n\n"
            "Provide feedback on strengths, weaknesses, formatting issues, and improvement suggestions. "
            "Format your response in clean Markdown with appropriate headers."
        )

    # Call LLM
    response = call_llm(prompt, system_prompt=system_prompt)
    
    # Process output for ATS mode, or return Markdown for others
    if mode == "ATS_MATCHING":
        try:
            r = response.strip()
            if r.startswith("```json"):
                r = r[7:-3].strip()
            elif r.startswith("```"):
                r = r[3:-3].strip()
            data = json.loads(r)
            
            score = data.get("ats_score", 0)
            missing = ", ".join(data.get("missing_skills", [])) or "None"
            sugg = data.get("suggestions", "")
            
            final_report = (
                f"### ATS Match Analysis\n\n"
                f"**ATS Score**: {score}/100\n\n"
                f"**Missing Skills**: {missing}\n\n"
                f"**Suggestions**: {sugg}"
            )
        except Exception:
            final_report = "### ATS Match Analysis\nFailed to calculate ATS match score."
    else:
        # All other modes return pure Markdown
        title = mode.replace("_", " ").title()
        final_report = f"### {title}\n\n{response.strip()}"

    return {"final_response": final_report}


def build_resume_analyzer() -> SequentialWorkflowRunner:
    runner = SequentialWorkflowRunner("ResumeAnalyzerWorkflow")
    runner.add_step("Dynamic Analysis", dynamic_analysis_step)
    return runner
