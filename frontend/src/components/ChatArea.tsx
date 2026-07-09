import React from 'react';
import { MessageBubble } from './MessageBubble';
import type { Message } from './MessageBubble';
interface ChatAreaProps {
  messages: Message[];
}

export const ChatArea: React.FC<ChatAreaProps> = ({ messages }) => {
  return (
    <div className="w-full max-w-3xl mx-auto px-4 py-8 flex flex-col space-y-4 pb-32">
      {messages.map((msg) => (
        <MessageBubble key={msg.id} role={msg.role} content={msg.content} sources={msg.sources} />
      ))}
    </div>
  );
};
