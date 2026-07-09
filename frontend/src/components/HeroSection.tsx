import React from 'react';
import { motion } from 'framer-motion';
import { Search, FileText, UploadCloud, FileBadge, Sparkles } from 'lucide-react';

interface HeroSectionProps {
  activeWorkspace?: 'general' | 'resume' | 'research';
}

export const HeroSection: React.FC<HeroSectionProps> = ({ activeWorkspace = 'general' }) => {
  if (activeWorkspace === 'resume') {
    return <ResumeHero />;
  }
  if (activeWorkspace === 'research') {
    return <ResearchHero />;
  }
  return <GeneralHero />;
};

const GeneralHero = () => (
  <div className="w-full flex-1 flex flex-col items-center justify-center pt-16 pb-4">
    {/* Centered Massive AI Orb */}
    <motion.div 
      animate={{ y: [0, -15, 0] }}
      transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      className="w-[100px] h-[100px] rounded-full relative flex items-center justify-center mb-10"
    >
      <div className="absolute inset-0 rounded-full bg-gradient-to-br from-primary via-accent to-secondary blur-[4px]"></div>
      <div className="absolute inset-1 rounded-full bg-gradient-to-br from-white/30 to-transparent mix-blend-overlay"></div>
      <div className="absolute top-2 left-4 w-3 h-3 bg-white rounded-full blur-[2px] opacity-80"></div>
      <div className="absolute inset-0 rounded-full shadow-[0_0_60px_rgba(168,85,247,0.4)]"></div>
    </motion.div>

    <h1 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">Ask Anything.</h1>
    <p className="text-[16px] text-text-muted mb-12 max-w-lg text-center leading-relaxed">
      Analyze resumes, research documents, search the web, and work with AI-powered workflows.
    </p>

    <div className="flex flex-wrap items-center justify-center gap-3 mb-16">
      <ActionPill icon={<FileText size={14} />} label="Resume Analysis" />
      <ActionPill icon={<Search size={14} />} label="Research Documents" />
      <ActionPill icon={<Sparkles size={14} />} label="Web Search" />
    </div>
  </div>
);

const ResumeHero = () => (
  <div className="w-full flex-1 flex flex-col items-center justify-center pt-12 pb-4 max-w-3xl mx-auto">
    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary/20 to-accent/20 flex items-center justify-center mb-6 border border-primary/30">
       <FileBadge size={32} className="text-primary" />
    </div>
    <h1 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">Resume Analyzer</h1>
    <p className="text-[16px] text-text-muted mb-12 text-center max-w-md leading-relaxed">
      Upload your resume to get instant ATS scoring, skills gap analysis, and tailored recommendations.
    </p>

    {/* Upload Card */}
    <div className="w-full glass-card p-10 flex flex-col items-center justify-center border-dashed border-2 border-white/10 hover:border-primary/50 transition-colors cursor-pointer group">
      <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
        <UploadCloud size={24} className="text-white/60 group-hover:text-primary" />
      </div>
      <span className="text-white font-medium mb-1">Click to upload or drag and drop</span>
      <span className="text-text-muted text-[13px]">PDF, DOCX, or TXT (Max 5MB)</span>
    </div>
  </div>
);

const ResearchHero = () => (
  <div className="w-full flex-1 flex flex-col items-center justify-center pt-12 pb-4 max-w-3xl mx-auto">
    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-secondary/20 to-primary/20 flex items-center justify-center mb-6 border border-secondary/30">
       <Search size={32} className="text-secondary" />
    </div>
    <h1 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">Research Assistant</h1>
    <p className="text-[16px] text-text-muted mb-12 text-center max-w-md leading-relaxed">
      Upload documents or search the web to extract insights, summarize long texts, and generate citations.
    </p>

    {/* Upload Card */}
    <div className="w-full glass-card p-10 flex flex-col items-center justify-center border-dashed border-2 border-white/10 hover:border-secondary/50 transition-colors cursor-pointer group">
      <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
        <UploadCloud size={24} className="text-white/60 group-hover:text-secondary" />
      </div>
      <span className="text-white font-medium mb-1">Upload research documents</span>
      <span className="text-text-muted text-[13px]">PDF, DOCX (Max 20MB)</span>
    </div>
  </div>
);

const ActionPill = ({ icon, label }: { icon: React.ReactNode, label: string }) => (
  <button className="flex items-center px-4 py-2 rounded-full glass-panel hover:bg-white/10 hover:border-primary/40 transition-colors text-[13px] font-medium text-text-muted hover:text-white">
    <span className="mr-2 opacity-70">{icon}</span>
    <span>{label}</span>
  </button>
);
