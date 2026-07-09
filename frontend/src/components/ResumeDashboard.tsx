import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, AlertTriangle, XCircle, ChevronRight, FileText } from 'lucide-react';

interface ResumeAnalysisData {
  ats_score: number;
  match_score: number;
  missing_skills: string[];
  strengths: string[];
  weaknesses: string[];
  suggestions: string;
}

export const ResumeDashboard: React.FC<{ data: ResumeAnalysisData; onReset?: () => void }> = ({ data, onReset }) => {
  return (
    <div className="w-full max-w-4xl mx-auto space-y-6 my-6">
      {/* Premium Header */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center border border-primary/20">
            <FileText size={20} className="text-primary" />
          </div>
          <div>
            <h2 className="text-[16px] font-bold text-white tracking-tight">Resume Analysis</h2>
            <p className="text-[13px] text-text-muted mt-0.5">Target Role Details Analyzed</p>
          </div>
        </div>
        {onReset && (
          <button 
            onClick={onReset}
            className="text-[13px] font-medium text-text-muted hover:text-white transition-colors flex items-center bg-white/5 px-4 py-2 rounded-xl border border-white/5 hover:bg-white/10 cursor-pointer"
          >
            Analyze Another Resume <ChevronRight size={14} className="ml-2" />
          </button>
        )}
      </div>

      {/* Top Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <ScoreCard title="ATS Match Score" score={data.ats_score} color="text-primary" />
        <ScoreCard title="Keyword Coverage" score={data.match_score} color="text-secondary" />
      </div>

      {/* Detailed Analysis Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        
        {/* Strengths */}
        <div className="glass-card p-5 hover-card">
          <div className="flex items-center text-primary mb-4">
             <CheckCircle2 size={18} className="mr-2" />
             <h3 className="font-semibold text-[14px] text-white">Strengths</h3>
          </div>
          <ul className="space-y-2.5 text-[13px] text-text-muted">
             {data.strengths.map((str, i) => (
               <li key={i} className="flex items-start">
                 <span className="w-1.5 h-1.5 rounded-full bg-primary mt-1.5 mr-2 shrink-0"></span> 
                 <span>{str}</span>
               </li>
             ))}
             {data.strengths.length === 0 && <span className="italic">No specific strengths listed.</span>}
          </ul>
        </div>

        {/* Missing Skills */}
        <div className="glass-card p-5 hover-card">
          <div className="flex items-center text-secondary mb-4">
             <XCircle size={18} className="mr-2" />
             <h3 className="font-semibold text-[14px] text-white">Missing Skills</h3>
          </div>
          <ul className="space-y-2.5 text-[13px] text-text-muted">
             {data.missing_skills.map((skill, i) => (
               <li key={i} className="flex items-start">
                 <span className="w-1.5 h-1.5 rounded-full bg-secondary mt-1.5 mr-2 shrink-0"></span> 
                 <span>{skill}</span>
               </li>
             ))}
             {data.missing_skills.length === 0 && <span className="italic">All keyword requirements met!</span>}
          </ul>
        </div>

        {/* Recommendations */}
        <div className="glass-card p-5 hover-card">
          <div className="flex items-center text-accent mb-4">
             <AlertTriangle size={18} className="mr-2" />
             <h3 className="font-semibold text-[14px] text-white">Recommendations</h3>
          </div>
          <div className="text-[13px] text-text-muted leading-relaxed whitespace-pre-line">
             {data.suggestions || 'No recommendations generated.'}
          </div>
        </div>

      </div>
    </div>
  );
};

const ScoreCard = ({ title, score, color }: { title: string; score: number; color: string }) => {
  const circumference = 2 * Math.PI * 36;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="glass-card p-6 flex items-center justify-between hover-card relative overflow-hidden">
      <div className="relative z-10">
         <h3 className="text-[13px] font-medium text-text-muted">{title}</h3>
         <div className="mt-2 text-4xl font-bold text-white tracking-tight">
           {score}<span className="text-xl text-text-muted font-normal ml-1">/100</span>
         </div>
      </div>
      
      <div className="relative w-24 h-24 z-10 flex-shrink-0">
        <svg className="w-full h-full transform -rotate-90 drop-shadow-md" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="36" stroke="currentColor" strokeWidth="6" fill="transparent" className="text-white/5" />
          
          <motion.circle 
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset }}
            transition={{ duration: 1.5, ease: "easeOut" }}
            cx="50" cy="50" r="36" 
            stroke="currentColor" 
            strokeWidth="6" 
            fill="transparent" 
            strokeDasharray={circumference}
            strokeLinecap="round"
            className={color} 
          />
        </svg>
      </div>
    </div>
  );
};
