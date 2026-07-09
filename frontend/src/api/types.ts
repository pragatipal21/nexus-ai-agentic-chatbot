export interface User {
  id: string;
  email: string;
  full_name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface Workspace {
  id: string;
  name: string;
  type: 'general' | 'resume' | 'research';
  docsCount?: number;
}

export interface ChatSession {
  id: string;
  title: string;
  workspace_id: string;
  created_at: string;
}

export interface Citation {
  title: string;
  url_or_page: string;
  confidence_score: number;
  chunk_id: string;
  text?: string;
}

export interface TraceItem {
  tool_name: string;
  status: 'success' | 'failed' | 'active' | 'pending';
  duration_seconds?: number;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Citation[];
  tool_trace?: TraceItem[];
}

export interface ResumeAnalysisResponse {
  ats_score: number;
  match_score: number;
  missing_skills: string[];
  strengths: string[];
  weaknesses: string[];
  suggestions: string;
  tool_trace: TraceItem[];
}

export interface ResearchResponse {
  summary: string;
  sources: Citation[];
  extracted_insights: string[];
  tool_trace: TraceItem[];
}
