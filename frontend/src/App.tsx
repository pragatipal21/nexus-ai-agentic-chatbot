import React, { useState, useEffect, useRef } from 'react';
import { Sidebar } from './components/Sidebar';
import { HeroSection } from './components/HeroSection';
import { ChatArea } from './components/ChatArea';
import { ChatInput } from './components/ChatInput';
import { ToolTracePanel } from './components/ToolTracePanel';
import { ResumeDashboard } from './components/ResumeDashboard';
import { AuthScreen } from './components/AuthScreen';
import { useAuth } from './hooks/useAuth';
import { useWorkspace } from './hooks/useWorkspace';
import { useChat } from './hooks/useChat';
import { useResume } from './hooks/useResume';
import { useResearch } from './hooks/useResearch';
import { chatApi } from './api/chat';
import { exportApi, triggerDownload } from './api/export';
import { Search, Download, Settings, User, Activity, FileText, Database, Plus, Loader2, ArrowLeft, UploadCloud } from 'lucide-react';
import { motion } from 'framer-motion';

import type { Message } from './components/MessageBubble';

function App() {
  const { user, token, loading: authLoading } = useAuth();
  
  // Workspace management state
  const [activeWorkspaceId, setActiveWorkspaceId] = useState<string | null>(null);
  const [activeWorkspaceType, setActiveWorkspaceType] = useState<'general' | 'resume' | 'research'>('general');
  const { workspaces, createWorkspace } = useWorkspace();

  // Chat sessions state
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const { createSession } = useChat(activeWorkspaceId || undefined);
  
  // Messages & workflow traces
  const [messages, setMessages] = useState<Message[]>([]);
  const [traces, setTraces] = useState<any[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isWorkflowOpen, setIsWorkflowOpen] = useState(false);
  
  // Active Document Override State (cleared after first use)
  const [pendingActiveDocuments, setPendingActiveDocuments] = useState<string[] | undefined>(undefined);

  // Resume Upload Analysis State
  const { analyzeResume, isAnalyzing, analysisResult } = useResume();
  const [jdText, setJdText] = useState('');
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);

  // Research Assistant Doc Upload State
  const { uploadDoc, isUploading } = useResearch();
  const [docUploadSuccess, setDocUploadSuccess] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Synchronize dynamic message list from active session
  useEffect(() => {
    if (activeSessionId) {
      const loadMessages = async () => {
        try {
          const list = await chatApi.getMessages(activeSessionId);
          setMessages(list.map(m => ({
            id: m.id,
            role: m.role,
            content: m.content,
            sources: m.sources,
            tool_trace: m.tool_trace
          })));
        } catch (err) {
          console.error("Failed to load chat history:", err);
        }
      };
      loadMessages();
    } else {
      setMessages([]);
      setTraces([]);
    }
  }, [activeSessionId]);

  // Automatically scroll messages on new token
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSendMessage = async (content: string, file?: File) => {
    if (isGenerating) return;

    let finalContent = content.trim();
    
    if (file && activeWorkspaceId) {
      setIsGenerating(true);
      try {
        if (activeWorkspaceType === 'resume') {
          setUploadProgress(60);
          await analyzeResume({ file, jdText });
          setUploadProgress(100);
          setTimeout(() => setUploadProgress(null), 1000);
        } else {
          const docRes = await uploadDoc({ workspaceId: activeWorkspaceId, file });
          setPendingActiveDocuments([docRes.document_id]);
        }
        if (!finalContent) {
          finalContent = `I have attached a file named "${file.name}".`;
        }
      } catch (err) {
        console.error(err);
        alert("Failed to upload the attached file.");
        setIsGenerating(false);
        return;
      }
      setIsGenerating(false);
    }

    if (!finalContent) return;

    let currentSessionId = activeSessionId;
    
    // Auto-create a chat session if none is active
    if (!currentSessionId && activeWorkspaceId) {
      try {
        const title = finalContent.substring(0, 30) + (finalContent.length > 30 ? '...' : '');
        const newSess = await createSession({ workspaceId: activeWorkspaceId, title });
        currentSessionId = newSess.id;
        setActiveSessionId(newSess.id);
      } catch (err) {
        console.error("Failed to auto-create session:", err);
        return;
      }
    }

    if (!currentSessionId) return;

    const userMsg: Message = { id: crypto.randomUUID(), role: 'user', content: finalContent };
    const assistantId = crypto.randomUUID();
    const assistantMsg: Message = { id: assistantId, role: 'assistant', content: '' };
    
    setMessages(prev => [...prev, userMsg, assistantMsg]);
    setIsGenerating(true);
    setTraces([]); 
    setIsWorkflowOpen(true); 

    try {
      const safeToken = token || "";
      const streamUrl = chatApi.streamChatUrl(currentSessionId);
      
      const payload: any = { message: finalContent, workspace_id: activeWorkspaceId };
      if (pendingActiveDocuments !== undefined) {
          payload.active_document_ids = pendingActiveDocuments;
      }
      
      const response = await fetch(streamUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${safeToken}`
        },
        body: JSON.stringify(payload)
      });
      
      // Clear pending documents after a successful request sends them
      setPendingActiveDocuments(undefined);

      if (!response.body) throw new Error("No response body");
      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");

      let accumulatedAnswer = "";
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        buffer += chunk;
        
        let boundary = buffer.indexOf("\n\n");
        while (boundary !== -1) {
          const rawEvent = buffer.slice(0, boundary).trim();
          buffer = buffer.slice(boundary + 2);
          
          if (!rawEvent) {
             boundary = buffer.indexOf("\n\n");
             continue;
          }
          
          if (rawEvent.startsWith("data: ")) {
            const dataStr = rawEvent.substring(6); // remove 'data: '
            try {
              const data = JSON.parse(dataStr);
              
              if (data.type === "tool_trace") {
                setTraces(prev => [...prev, ...data.trace]);
              }
              if (data.type === "sources") {
                setMessages(prev => prev.map(msg => 
                  msg.id === assistantId ? { ...msg, sources: data.sources } : msg
                ));
              }
              if (data.type === "token") {
                accumulatedAnswer += data.text;
                setMessages(prev => prev.map(msg => 
                  msg.id === assistantId ? { ...msg, content: accumulatedAnswer } : msg
                ));
              }
              if (data.type === "done") break;
            } catch (e: any) {
              console.error("JSON Parse Error on event stream", e);
            }
          }
          boundary = buffer.indexOf("\n\n");
        }
      }
    } catch (error) {
      console.error("Streaming Error:", error);
      setMessages(prev => prev.map(msg => 
        msg.id === assistantId ? { ...msg, content: msg.content + "\n\n*[Error: Could not connect to backend]*" } : msg
      ));
    } finally {
      setIsGenerating(false);
    }
  };

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setTraces([]);
  };

  const handleExport = async (format: 'pdf' | 'docx' | 'md') => {
    if (!activeSessionId) return;
    try {
      const blob = await exportApi.exportChatHistory(activeSessionId, format);
      triggerDownload(blob, `Workspace_Export_${activeSessionId}.${format}`);
    } catch (err) {
      alert("Failed to export chat logs.");
    }
  };

  const handleResumeUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadProgress(20);
    try {
      setUploadProgress(60);
      await analyzeResume({ file, jdText });
      setUploadProgress(100);
      setTimeout(() => setUploadProgress(null), 1000);
    } catch (err) {
      alert("Resume analysis failed.");
      setUploadProgress(null);
    }
  };

  const handleDocUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeWorkspaceId) return;
    try {
      setDocUploadSuccess(null);
      await uploadDoc({ workspaceId: activeWorkspaceId, file });
      setDocUploadSuccess(`Successfully uploaded and parsed "${file.name}"`);
    } catch (err) {
      alert("Document upload failed.");
    }
  };

  // handleUpload is intentionally removed as it is not used in the render function

  const getWorkspaceTitle = () => {
    const ws = workspaces.find(w => w.id === activeWorkspaceId);
    return ws ? ws.name : 'Workspace';
  };

  // Render auth loading page
  if (authLoading) {
    return (
      <div className="w-screen h-screen bg-bg-base flex items-center justify-center text-white">
        <Loader2 className="animate-spin text-primary mr-3" size={32} />
        <span className="font-medium text-lg">Initializing Nexus AI...</span>
      </div>
    );
  }

  // Enforce auth protected route
  if (!user) {
    return <AuthScreen />;
  }

  return (
    <div className="flex h-screen w-full bg-bg-base text-text-primary overflow-hidden font-sans">
      
      {/* Left Sidebar */}
      <Sidebar 
        activeWorkspaceId={activeWorkspaceId} 
        setActiveWorkspaceId={setActiveWorkspaceId}
        activeWorkspaceType={activeWorkspaceType}
        setActiveWorkspaceType={setActiveWorkspaceType}
        activeSessionId={activeSessionId}
        setActiveSessionId={setActiveSessionId}
        onNewChat={handleNewChat}
      />
      
      {/* Main Content Area */}
      <main className="flex-1 h-full relative flex flex-col bg-bg-surface overflow-hidden">
        
        {/* Render Workspace Dashboard if no workspace selected */}
        {!activeWorkspaceId ? (
          <div className="flex-1 overflow-y-auto w-full p-8 flex flex-col items-center">
            <div className="w-full max-w-5xl mx-auto space-y-8 my-8 px-4">
              <div className="flex items-center justify-between mb-8">
                <div>
                   <h1 className="text-3xl font-bold text-white tracking-tight">Your Workspaces</h1>
                   <p className="text-[14px] text-text-muted mt-1">Select a workspace from the sidebar or choose below to start analyzing files.</p>
                </div>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                {workspaces.map((ws, idx) => (
                  <motion.div 
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: idx * 0.1 }}
                    key={ws.id} 
                    onClick={() => {
                      setActiveWorkspaceId(ws.id);
                      setActiveWorkspaceType(ws.type);
                    }}
                    className="glass-card p-6 hover-card cursor-pointer group flex flex-col h-[200px]"
                  >
                    <div className="flex items-center justify-between mb-4">
                      <div className={`w-10 h-10 rounded-xl flex items-center justify-center border
                        ${ws.type === 'resume' ? 'bg-primary/10 border-primary/20 text-primary' : 
                          ws.type === 'research' ? 'bg-secondary/10 border-secondary/20 text-secondary' : 
                          'bg-white/5 border-white/10 text-white'}`}
                      >
                        {ws.type === 'resume' ? <FileText size={20} /> : 
                         ws.type === 'research' ? <Search size={20} /> : 
                         <Database size={20} />}
                      </div>
                      <span className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md
                        ${ws.type === 'resume' ? 'bg-primary/10 text-primary' : 
                          ws.type === 'research' ? 'bg-secondary/10 text-secondary' : 
                          'bg-white/5 text-text-muted'}`}
                      >
                        {ws.type}
                      </span>
                    </div>
                    
                    <h2 className="text-[16px] font-semibold text-white mb-2 group-hover:text-primary transition-colors">{ws.name}</h2>
                    
                    <div className="mt-auto pt-4 flex items-center justify-between text-[13px] text-text-muted border-t border-white/5">
                       <span className="flex items-center"><FileText size={14} className="mr-1.5 opacity-60" /> Workspace Mode</span>
                       <span>Enter Workspace &rarr;</span>
                    </div>
                  </motion.div>
                ))}
                
                <motion.div 
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: workspaces.length * 0.1 }}
                  onClick={() => {
                    const name = prompt('Enter new workspace name:');
                    if (name && name.trim()) {
                      createWorkspace({ name, type: 'general' });
                    }
                  }}
                  className="border-2 border-dashed border-white/10 rounded-2xl p-6 flex flex-col items-center justify-center cursor-pointer hover:border-primary/40 hover:bg-white/5 transition-all group min-h-[200px]"
                >
                  <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform group-hover:bg-primary/20 group-hover:text-primary text-text-muted">
                     <Plus size={24} />
                  </div>
                  <span className="text-white font-medium">Create Workspace</span>
                  <span className="text-text-muted text-[13px] mt-1">Start a new isolated context</span>
                </motion.div>
              </div>
            </div>
          </div>
        ) : (
          <>
            {/* Top Navigation */}
            <header className="h-16 border-b border-white/5 flex items-center justify-between px-6 shrink-0 z-20 glass-panel">
              <div className="flex-1 flex items-center">
                <button 
                  onClick={() => setActiveWorkspaceId(null)}
                  className="mr-3 text-text-muted hover:text-white transition-colors"
                  title="Back to Dashboard"
                >
                  <ArrowLeft size={16} />
                </button>
                <span className="text-[14px] font-semibold text-text-muted">{getWorkspaceTitle()}</span>
              </div>
              
              <div className="flex-1 flex justify-center">
                <span className="text-[13px] font-medium text-white/80 bg-white/5 px-4 py-1.5 rounded-full border border-white/5">
                  {activeSessionId ? 'Chat Active' : 'New Session'}
                </span>
              </div>
              
              <div className="flex-1 flex items-center justify-end space-x-2">
                {activeSessionId && (
                  <>
                    <button 
                      onClick={() => handleExport('pdf')}
                      className="w-8 h-8 rounded-full flex items-center justify-center text-text-muted hover:text-white hover:bg-white/10 transition-colors"
                      title="Export PDF"
                    >
                      <Download size={16} />
                    </button>
                    <button 
                      onClick={() => handleExport('md')}
                      className="w-8 h-8 rounded-full flex items-center justify-center text-text-muted hover:text-white hover:bg-white/10 transition-colors"
                      title="Export Markdown"
                    >
                      <FileText size={16} />
                    </button>
                  </>
                )}
                <button className="w-8 h-8 rounded-full flex items-center justify-center text-text-muted hover:text-white hover:bg-white/10 transition-colors">
                  <Settings size={16} />
                </button>
                <button onClick={() => setIsWorkflowOpen(!isWorkflowOpen)} className={`px-3 py-1.5 rounded-full flex items-center text-[13px] font-medium transition-colors border ${isWorkflowOpen ? 'bg-primary/20 text-primary border-primary/30' : 'text-text-muted hover:text-white hover:bg-white/10 border-transparent'}`}>
                  <Activity size={14} className="mr-2" /> Workflow
                </button>
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary to-accent flex items-center justify-center ml-2 shadow-lg shadow-primary/20">
                  <User size={16} className="text-white" />
                </div>
              </div>
            </header>

            {/* Scrollable Area */}
            <div className="flex-1 overflow-y-auto relative w-full flex flex-col items-center">
              {messages.length === 0 ? (
                 <>
                   {/* Workspace specific heroes or widgets */}
                   {activeWorkspaceType === 'resume' ? (
                     <div className="w-full flex-1 flex flex-col items-center justify-center pt-12 pb-4 max-w-3xl mx-auto px-4">
                       <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary/20 to-accent/20 flex items-center justify-center mb-6 border border-primary/30">
                          <FileText size={32} className="text-primary" />
                       </div>
                       <h1 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">Resume Analyzer</h1>
                       <p className="text-[16px] text-text-muted mb-6 text-center max-w-md leading-relaxed">
                         Upload your resume to get instant ATS scoring, skills gap analysis, and recommendations.
                       </p>

                       {/* Optional Job Description text area */}
                       <div className="w-full mb-6">
                         <label className="text-[12px] font-bold text-text-muted uppercase tracking-wider block mb-2 ml-1">Target Job Description (Optional)</label>
                         <textarea
                           rows={3}
                           placeholder="Paste job description keywords here to check match details..."
                           value={jdText}
                           onChange={(e) => setJdText(e.target.value)}
                           className="w-full bg-white/5 border border-white/10 rounded-xl p-3 text-[14px] text-white placeholder:text-white/20 focus:outline-none focus:border-primary/50 transition-colors font-medium resize-none"
                         />
                       </div>

                       {/* Resume Dashboard Display if analyzed */}
                       {analysisResult ? (
                         <ResumeDashboard data={analysisResult} />
                       ) : (
                         <label className="w-full glass-card p-10 flex flex-col items-center justify-center border-dashed border-2 border-white/10 hover:border-primary/50 transition-colors cursor-pointer group">
                           <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                             {isAnalyzing ? <Loader2 className="animate-spin text-primary" size={24} /> : <UploadCloud size={24} className="text-white/60 group-hover:text-primary" />}
                           </div>
                           <span className="text-white font-medium mb-1">{isAnalyzing ? 'Analyzing Resume...' : 'Click to upload or drag and drop'}</span>
                           <span className="text-text-muted text-[13px]">PDF, DOCX, or TXT (Max 5MB)</span>
                           {uploadProgress !== null && (
                             <div className="w-full max-w-xs bg-white/10 rounded-full h-1.5 mt-4 overflow-hidden">
                               <div className="bg-primary h-full transition-all duration-300" style={{ width: `${uploadProgress}%` }}></div>
                             </div>
                           )}
                           <input type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={handleResumeUpload} disabled={isAnalyzing} />
                         </label>
                       )}
                     </div>
                   ) : activeWorkspaceType === 'research' ? (
                     <div className="w-full flex-1 flex flex-col items-center justify-center pt-12 pb-4 max-w-3xl mx-auto px-4">
                       <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-secondary/20 to-primary/20 flex items-center justify-center mb-6 border border-secondary/30">
                          <Search size={32} className="text-secondary" />
                       </div>
                       <h1 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">Research Assistant</h1>
                       <p className="text-[16px] text-text-muted mb-12 text-center max-w-md leading-relaxed">
                         Upload documents or search the web to extract insights, summarize long texts, and generate citations.
                       </p>

                       {docUploadSuccess && (
                         <div className="w-full mb-4 p-3 rounded-xl border border-primary/20 bg-primary/5 text-primary text-[13px] font-medium text-center">
                           {docUploadSuccess}
                         </div>
                       )}

                       {/* Upload Card */}
                       <label className="w-full glass-card p-10 flex flex-col items-center justify-center border-dashed border-2 border-white/10 hover:border-secondary/50 transition-colors cursor-pointer group">
                         <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                           {isUploading ? <Loader2 className="animate-spin text-secondary" size={24} /> : <UploadCloud size={24} className="text-white/60 group-hover:text-secondary" />}
                         </div>
                         <span className="text-white font-medium mb-1">{isUploading ? 'Uploading & Indexing...' : 'Upload research documents'}</span>
                         <span className="text-text-muted text-[13px]">PDF, DOCX, TXT (Max 20MB)</span>
                         <input type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={handleDocUpload} disabled={isUploading} />
                       </label>
                     </div>
                   ) : (
                     <HeroSection activeWorkspace={activeWorkspaceType} />
                   )}
                 </>
              ) : (
                 <ChatArea messages={messages} />
              )}
              <div ref={messagesEndRef} />
              
              {/* Floating Chat Input Area */}
              <div className="w-[80%] max-w-3xl mt-auto shrink-0 relative z-20 pb-8 pt-4">
                 <ChatInput onSend={handleSendMessage} disabled={isGenerating} />
              </div>
            </div>
          </>
        )}
      </main>

      {/* Right Drawer (Workflow Trace) */}
      {isWorkflowOpen && (
        <div className="w-[320px] h-full border-l border-white/5 bg-bg-card shadow-2xl shrink-0 flex flex-col z-30 transform transition-transform">
          <ToolTracePanel onClose={() => setIsWorkflowOpen(false)} traces={traces} />
        </div>
      )}

    </div>
  );
}

export default App;
