import React from 'react';
import { motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import { CitationBadge } from './CitationBadge';
import { Hexagon, Download } from 'lucide-react';

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
}

export const MessageBubble: React.FC<Omit<Message, 'id'>> = ({ role, content, sources }) => {
  const isUser = role === 'user';

  return (
    <motion.div 
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className={`w-full flex ${isUser ? 'justify-end' : 'justify-start'} mb-8 group`}
    >
      {!isUser && (
        <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-primary to-accent flex items-center justify-center mr-4 shrink-0 mt-1 shadow-lg shadow-primary/20">
          <Hexagon size={16} className="text-white fill-white/20" />
        </div>
      )}
      <div 
        className={`max-w-[85%] p-5 rounded-[24px] ${
          isUser 
            ? 'bg-gradient-to-br from-primary to-secondary text-white shadow-lg shadow-primary/10 rounded-tr-sm' 
            : 'glass-card text-text-primary rounded-tl-sm'
        }`}
      >
        {isUser ? (
          <p className="text-[15px] leading-relaxed font-medium">{content}</p>
        ) : (
          <div className="prose prose-invert prose-sm max-w-none prose-p:leading-relaxed prose-headings:text-white prose-a:text-accent prose-strong:text-white">
            <ReactMarkdown
              components={{
                img: ({ node, ...props }) => {
                  const handleDownload = (url: string) => {
                    try {
                      const urlObj = new URL(url);
                      const filename = url.split('/').pop() || 'generated-image.png';
                      // Point to the dedicated download endpoint which forces Content-Disposition: attachment
                      const downloadUrl = `${urlObj.origin}/api/v1/documents/download/image/${filename}`;
                      
                      const link = document.createElement('a');
                      link.href = downloadUrl;
                      link.setAttribute('download', '');
                      document.body.appendChild(link);
                      link.click();
                      document.body.removeChild(link);
                    } catch (error) {
                      console.error("Download failed", error);
                      window.open(url, '_blank');
                    }
                  };
                  return (
                    <div className="relative group/img inline-block rounded-lg overflow-hidden my-4 border border-white/10 shadow-lg">
                      <img {...props} className="block m-0 max-w-full" />
                      <button 
                        onClick={() => props.src && handleDownload(props.src)}
                        className="absolute top-2 right-2 px-3 py-1.5 bg-black/70 hover:bg-black/90 rounded-md text-white opacity-0 group-hover/img:opacity-100 transition-all duration-200 flex items-center gap-2 text-xs font-medium backdrop-blur-sm cursor-pointer shadow-xl"
                        title="Download image"
                      >
                        <Download size={14} />
                        Download
                      </button>
                    </div>
                  );
                }
              }}
            >
              {content}
            </ReactMarkdown>
            {/* Render citations if sources exist */}
            {sources && sources.length > 0 && (
              <div className="mt-4 pt-3 border-t border-white/10 flex flex-wrap gap-2">
                 {sources.map((src, idx) => (
                    <CitationBadge key={idx} source={src} index={idx + 1} />
                 ))}
              </div>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
};
