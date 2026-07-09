import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface Source {
  title: string;
  url_or_page: string;
  confidence_score: number;
  chunk_id: string;
  text?: string;
}

export const CitationBadge: React.FC<{ source: Source, index: number }> = ({ source, index }) => {
  const [showPopover, setShowPopover] = useState(false);

  return (
    <span className="relative inline-block ml-1">
      <sup 
        className="cursor-pointer text-[10px] font-bold text-primary bg-primary/10 rounded-full px-1.5 py-0.5 hover:bg-primary/20 transition-colors border border-primary/20"
        onMouseEnter={() => setShowPopover(true)}
        onMouseLeave={() => setShowPopover(false)}
      >
        {index}
      </sup>
      
      <AnimatePresence>
      {showPopover && (
        <motion.div 
          initial={{ opacity: 0, y: 10, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 10, scale: 0.95 }}
          transition={{ duration: 0.15 }}
          className="absolute bottom-full mb-2 left-1/2 transform -translate-x-1/2 w-64 p-3 glass-panel rounded-xl shadow-2xl z-50 pointer-events-none"
        >
          <div className="font-semibold text-white text-[12px] border-b border-white/10 pb-2 mb-2 break-words leading-tight">
            {source.title} <span className="text-text-muted font-normal ml-1">p.{source.url_or_page}</span>
          </div>
          <div className="text-[11px] text-primary/80 font-medium mb-1">
            Match: {(source.confidence_score * 100).toFixed(1)}%
          </div>
          <div className="text-[11px] text-text-muted leading-relaxed line-clamp-3">
            {source.text || "Retrieved chunk context..."}
          </div>
        </motion.div>
      )}
      </AnimatePresence>
    </span>
  );
};
