import React, { useState, useRef } from 'react';
import { Paperclip, Mic, ArrowUp, Sparkles, X, FileText } from 'lucide-react';

interface ChatInputProps {
  onSend: (message: string, file?: File) => void;
  disabled?: boolean;
}

export const ChatInput: React.FC<ChatInputProps> = ({ onSend, disabled }) => {
  const [text, setText] = useState('');
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = () => {
    if ((!text.trim() && !attachedFile) || disabled) return;
    onSend(text, attachedFile || undefined);
    setText('');
    setAttachedFile(null);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setText(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setAttachedFile(file);
    }
    // Clear input value so the same file can be selected again
    e.target.value = '';
  };

  return (
    <div className="w-full relative group">
      {/* Outer subtle glow on hover */}
      <div className="absolute -inset-1 bg-gradient-to-r from-primary/10 via-secondary/5 to-primary/10 rounded-[28px] blur-lg opacity-0 group-hover:opacity-100 transition-opacity duration-500"></div>
      
      <div className="glass-input rounded-[24px] p-2 flex flex-col relative z-10 transition-shadow focus-within:shadow-[0_0_40px_rgba(168,85,247,0.15)] focus-within:border-primary/40">
        
        {/* Attached File Preview Chip */}
        {attachedFile && (
          <div className="flex items-center px-3 pt-2 pb-1">
            <div className="flex items-center bg-white/5 border border-white/10 rounded-xl px-3 py-2 max-w-sm">
              <FileText size={18} className="text-primary mr-2" />
              <div className="flex flex-col mr-3 overflow-hidden">
                <span className="text-sm font-medium text-white truncate">{attachedFile.name}</span>
                <span className="text-xs text-white/50">{(attachedFile.size / 1024 / 1024).toFixed(2)} MB</span>
              </div>
              <button 
                onClick={() => setAttachedFile(null)}
                className="p-1 rounded-full hover:bg-white/10 text-white/60 hover:text-white transition-colors"
              >
                <X size={16} />
              </button>
            </div>
          </div>
        )}

        {/* Input Textarea */}
        <div className="flex items-start px-3 py-2">
          <span className="mt-1 mr-3 text-primary">
            <Sparkles size={18} />
          </span>
          <textarea
            ref={textareaRef}
            value={text}
            onChange={handleInput}
            disabled={disabled}
            placeholder="Ask anything or type '/' for commands..."
            className="flex-1 min-h-[24px] bg-transparent text-white placeholder:text-text-muted resize-none outline-none py-0.5 text-[15px] font-medium disabled:opacity-50"
            rows={1}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit();
              }
            }}
          />
        </div>
        
        {/* Bottom Toolbar */}
        <div className="flex items-center justify-between px-2 pt-2 mt-1">
          
          <div className="flex items-center space-x-1">
            <label className="w-8 h-8 rounded-full flex items-center justify-center text-text-muted hover:text-white hover:bg-white/10 transition-colors cursor-pointer">
              <Paperclip size={18} />
              <input type="file" className="hidden" accept=".pdf,.docx,.txt" onChange={handleFileChange} disabled={disabled} />
            </label>
            <button className="w-8 h-8 rounded-full flex items-center justify-center text-text-muted hover:text-white hover:bg-white/10 transition-colors">
              <Mic size={18} />
            </button>
          </div>

          <div className="flex items-center">
            <button 
              onClick={handleSubmit}
              disabled={(!text.trim() && !attachedFile) || disabled}
              className={`w-8 h-8 rounded-full flex items-center justify-center transition-all duration-300 ${
                (text.trim() || attachedFile) && !disabled 
                ? 'bg-white text-bg-base hover:scale-105 shadow-[0_0_15px_rgba(255,255,255,0.3)] cursor-pointer' 
                : 'bg-white/10 text-white/30 cursor-not-allowed'
              }`}
            >
              <ArrowUp size={18} strokeWidth={2.5} />
            </button>
          </div>
          
        </div>

      </div>
      
      <div className="text-center mt-3">
         <span className="text-[11px] text-text-muted">Nexus AI can make mistakes. Consider verifying important information.</span>
      </div>
    </div>
  );
};
