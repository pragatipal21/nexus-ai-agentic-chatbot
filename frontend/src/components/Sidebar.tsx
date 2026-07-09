import React, { useState } from 'react';
import { PlusCircle, LayoutDashboard, FileText, Search, MessageSquare, Hexagon, UserCircle, Plus, Trash2, Edit2, LogOut } from 'lucide-react';
import { useWorkspace } from '../hooks/useWorkspace';
import { useChat } from '../hooks/useChat';
import { useAuth } from '../hooks/useAuth';

interface SidebarProps {
  activeWorkspaceId: string | null;
  setActiveWorkspaceId: (id: string | null) => void;
  activeWorkspaceType: 'general' | 'resume' | 'research';
  setActiveWorkspaceType: (type: 'general' | 'resume' | 'research') => void;
  activeSessionId: string | null;
  setActiveSessionId: (id: string | null) => void;
  onNewChat: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeWorkspaceId,
  setActiveWorkspaceId,
  activeWorkspaceType: _,
  setActiveWorkspaceType,
  activeSessionId,
  setActiveSessionId,
  onNewChat,
}) => {
  const { user, logout } = useAuth();
  const { workspaces, createWorkspace, deleteWorkspace, updateWorkspace } = useWorkspace();
  const { sessions, deleteSession } = useChat(activeWorkspaceId || undefined);
  const [showCreateInput, setShowCreateInput] = useState(false);
  const [newWsName, setNewWsName] = useState('');
  const [newWsType, setNewWsType] = useState<'general' | 'resume' | 'research'>('general');

  const handleCreateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWsName.trim()) return;
    try {
      const created = await createWorkspace({ name: newWsName, type: newWsType });
      setActiveWorkspaceId(created.id);
      setActiveWorkspaceType(created.type);
      setNewWsName('');
      setShowCreateInput(false);
    } catch (err) {
      console.error('Failed to create workspace:', err);
    }
  };

  const handleRenameWorkspace = async (id: string, currentName: string, type: string) => {
    const newName = prompt('Rename workspace:', currentName);
    if (!newName || !newName.trim() || newName === currentName) return;
    try {
      await updateWorkspace({ id, name: newName, type });
    } catch (err) {
      console.error('Failed to rename workspace:', err);
    }
  };

  const handleDeleteWorkspace = async (id: string, name: string) => {
    if (!confirm(`Are you sure you want to delete workspace "${name}"?`)) return;
    try {
      await deleteWorkspace(id);
      if (activeWorkspaceId === id) {
        setActiveWorkspaceId(null);
      }
    } catch (err) {
      console.error('Failed to delete workspace:', err);
    }
  };

  const handleDeleteSession = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this chat session?')) return;
    try {
      await deleteSession(id);
      if (activeSessionId === id) {
        setActiveSessionId(null);
      }
    } catch (err) {
      console.error('Failed to delete session:', err);
    }
  };

  const getIconForType = (type: string) => {
    switch (type) {
      case 'resume':
        return <FileText size={16} />;
      case 'research':
        return <Search size={16} />;
      default:
        return <LayoutDashboard size={16} />;
    }
  };

  return (
    <aside className="w-[280px] h-full bg-bg-base flex flex-col shrink-0 text-text-primary p-4 border-r border-white/5">
      
      {/* Brand Header */}
      <div className="flex items-center mb-6 pl-2 justify-between">
        <div className="flex items-center">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-primary to-accent flex items-center justify-center mr-3 shadow-lg shadow-primary/20">
            <Hexagon size={18} className="text-white fill-white/20" />
          </div>
          <span className="font-bold text-[18px] tracking-wide text-white">Nexus AI</span>
        </div>
      </div>

      {/* New Chat Button */}
      <button 
        disabled={!activeWorkspaceId}
        onClick={onNewChat}
        className="w-full bg-primary/10 hover:bg-primary/20 text-primary border border-primary/20 hover:border-primary/40 transition-all duration-200 rounded-xl py-3 px-4 flex items-center mb-6 shadow-sm group disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
      >
         <PlusCircle size={18} className="mr-3 group-hover:rotate-90 transition-transform duration-300" />
         <span className="font-semibold text-[14px]">New Chat</span>
      </button>

      <div className="flex-1 overflow-y-auto space-y-6 pr-1">
        
        {/* Workspaces Section */}
        <div>
          <div className="flex items-center justify-between mb-3 px-2">
            <h3 className="text-[11px] font-bold text-text-muted uppercase tracking-wider">Workspaces</h3>
            <button 
              onClick={() => setShowCreateInput(!showCreateInput)} 
              className="text-text-muted hover:text-white transition-colors"
            >
              <Plus size={16} />
            </button>
          </div>

          {showCreateInput && (
            <form onSubmit={handleCreateWorkspace} className="mb-3 p-3 rounded-xl bg-white/5 space-y-2 border border-white/5">
              <input
                type="text"
                placeholder="Workspace name..."
                value={newWsName}
                onChange={(e) => setNewWsName(e.target.value)}
                className="w-full bg-white/5 border border-white/10 rounded-lg p-2 text-[13px] text-white focus:outline-none focus:border-primary/40"
              />
              <select
                value={newWsType}
                onChange={(e) => setNewWsType(e.target.value as any)}
                className="w-full bg-bg-card border border-white/10 rounded-lg p-2 text-[13px] text-text-muted focus:outline-none"
              >
                <option value="general">General</option>
                <option value="resume">Resume Analyzer</option>
                <option value="research">Research Assistant</option>
              </select>
              <button 
                type="submit" 
                className="w-full bg-primary text-white text-[12px] font-semibold py-1.5 rounded-lg hover:bg-primary/95 transition-colors cursor-pointer"
              >
                Create
              </button>
            </form>
          )}

          <div className="space-y-1 max-h-[220px] overflow-y-auto">
            {workspaces.map((ws) => (
              <div 
                key={ws.id} 
                className={`group/ws flex items-center justify-between px-3 py-2 rounded-xl transition-all duration-200 text-[14px] font-medium 
                  ${activeWorkspaceId === ws.id 
                    ? 'bg-white/10 text-white shadow-sm' 
                    : 'text-text-muted hover:text-white hover:bg-white/5'
                  }`}
              >
                <button 
                  onClick={() => {
                    setActiveWorkspaceId(ws.id);
                    setActiveWorkspaceType(ws.type);
                  }}
                  className="flex-1 flex items-center text-left truncate cursor-pointer"
                >
                  <span className={`mr-3 ${activeWorkspaceId === ws.id ? 'text-primary' : 'opacity-70'}`}>
                    {getIconForType(ws.type)}
                  </span>
                  <span className="truncate">{ws.name}</span>
                </button>

                <div className="hidden group-hover/ws:flex items-center space-x-1 ml-2">
                  <button 
                    onClick={() => handleRenameWorkspace(ws.id, ws.name, ws.type)}
                    className="text-text-muted hover:text-white transition-colors"
                  >
                    <Edit2 size={12} />
                  </button>
                  <button 
                    onClick={() => handleDeleteWorkspace(ws.id, ws.name)}
                    className="text-text-muted hover:text-secondary transition-colors"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Sessions */}
        {activeWorkspaceId && (
          <div>
            <h3 className="text-[11px] font-bold text-text-muted mb-3 px-2 uppercase tracking-wider">Recent Sessions</h3>
            <div className="space-y-1 max-h-[240px] overflow-y-auto">
              {sessions.map((sess) => (
                <div
                  key={sess.id}
                  onClick={() => setActiveSessionId(sess.id)}
                  className={`group/sess flex items-center justify-between px-3 py-2.5 rounded-xl transition-all duration-200 text-[14px] font-medium cursor-pointer
                    ${activeSessionId === sess.id 
                      ? 'bg-white/5 text-white border border-white/5 shadow-sm' 
                      : 'text-text-muted hover:text-white hover:bg-white/5 border border-transparent'
                    }`}
                >
                  <div className="flex items-center truncate flex-1">
                    <span className="mr-3 opacity-70">
                      <MessageSquare size={16} />
                    </span>
                    <span className="truncate">{sess.title}</span>
                  </div>
                  <button
                    onClick={(e) => handleDeleteSession(e, sess.id)}
                    className="hidden group-hover/sess:block text-text-muted hover:text-secondary transition-colors ml-2"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))}
              {sessions.length === 0 && (
                <div className="text-[13px] text-text-muted italic px-2">No recent chats.</div>
              )}
            </div>
          </div>
        )}

      </div>

      {/* User Profile */}
      <div className="mt-4 pt-4 border-t border-white/5 flex items-center justify-between">
        <div className="flex items-center px-2 py-2 rounded-xl">
          <div className="w-9 h-9 rounded-full bg-bg-card border border-white/10 flex items-center justify-center mr-3 overflow-hidden">
             <UserCircle size={20} className="text-text-muted" />
          </div>
          <div className="flex flex-col items-start text-left">
            <span className="text-[14px] font-medium text-white truncate max-w-[120px]">{user?.full_name || 'Alex Developer'}</span>
            <span className="text-[11px] text-text-muted">Pro Plan</span>
          </div>
        </div>
        <button 
          onClick={logout} 
          className="p-2 text-text-muted hover:text-secondary hover:bg-white/5 rounded-xl transition-colors cursor-pointer"
          title="Sign Out"
        >
          <LogOut size={16} />
        </button>
      </div>

    </aside>
  );
};
