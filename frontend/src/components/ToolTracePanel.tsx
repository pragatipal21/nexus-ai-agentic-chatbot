import React from 'react';
import { X, CheckCircle, Circle, Database, Globe, Search, FileText, Activity } from 'lucide-react';
import { motion } from 'framer-motion';

interface ToolTracePanelProps {
  onClose: () => void;
  traces?: any[];
}

const getIconForTool = (toolName: string) => {
  const name = toolName.toLowerCase();
  if (name.includes('rag') || name.includes('retriev')) return <Search size={14} />;
  if (name.includes('web') || name.includes('search')) return <Globe size={14} />;
  if (name.includes('parse') || name.includes('resume')) return <FileText size={14} />;
  if (name.includes('index')) return <Database size={14} />;
  return <Activity size={14} />;
};

export const ToolTracePanel: React.FC<ToolTracePanelProps> = ({ onClose, traces = [] }) => {
  return (
    <div className="flex flex-col h-full bg-bg-card text-text-primary">
      <div className="flex items-center justify-between p-5 border-b border-white/5">
        <h3 className="font-semibold text-[15px] text-white">Workflow Trace</h3>
        <button 
          onClick={onClose}
          className="text-text-muted hover:text-white transition-colors p-1 rounded-md hover:bg-white/5"
        >
          <X size={18} />
        </button>
      </div>
      
      <div className="flex-1 overflow-y-auto p-6">
        <div className="relative">
          {/* Vertical Line */}
          <div className="absolute left-3.5 top-2 bottom-6 w-px bg-white/10 z-0"></div>
          
          <div className="space-y-6 relative z-10">
            {traces.length === 0 && (
              <div className="text-sm text-text-muted italic ml-2">Waiting for workflow events...</div>
            )}
            
            {traces.map((trace, idx) => {
              const isSuccess = trace.status === 'success';
              const isPending = trace.status === 'pending';
              const isActive = trace.status === 'active';
              
              return (
                <motion.div 
                  key={idx}
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: idx * 0.1 }}
                  className="flex items-start"
                >
                  <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 border-2 
                    ${isSuccess ? 'bg-primary/20 border-primary text-primary' : 
                      isActive ? 'bg-accent/20 border-accent text-accent animate-pulse' : 
                      'bg-bg-card border-white/20 text-white/40'}`}
                  >
                    {isSuccess ? <CheckCircle size={14} /> : 
                     isActive ? getIconForTool(trace.tool_name) : <Circle size={12} />}
                  </div>
                  
                  <div className="ml-4 flex-1">
                    <div className={`text-[14px] font-medium ${isPending ? 'text-text-muted' : 'text-white'}`}>
                      {trace.tool_name}
                    </div>
                    <div className="text-[12px] text-text-muted mt-0.5 flex items-center">
                      {getIconForTool(trace.tool_name)}
                      <span className="ml-1.5">{trace.duration_seconds ? `${trace.duration_seconds}s` : '...'}</span>
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
