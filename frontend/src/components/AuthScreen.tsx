import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Hexagon, Mail, Lock, User, ArrowRight, Loader2, Sparkles } from 'lucide-react';
import { useAuth } from '../lib/AuthContext';

export const AuthScreen: React.FC = () => {
  const { login: performLogin, register: performRegister } = useAuth();
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password || (!isLogin && !fullName)) {
      setError('Please fill in all fields.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      if (isLogin) {
        await performLogin(email, password);
      } else {
        await performRegister(email, password, fullName);
        setIsLogin(true); // Toggle to login view on success
        setEmail('');
        setPassword('');
        setFullName('');
      }
    } catch (err: any) {
      setError(err?.message || 'Authentication failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full bg-bg-base text-text-primary flex items-center justify-center relative overflow-hidden font-sans">
      
      {/* Background Animated Orb mesh */}
      <div className="absolute top-1/4 left-1/4 w-[400px] h-[400px] rounded-full bg-primary/10 blur-[100px] animate-pulse"></div>
      <div className="absolute bottom-1/4 right-1/4 w-[400px] h-[400px] rounded-full bg-secondary/10 blur-[100px] animate-pulse" style={{ animationDelay: '3s' }}></div>

      {/* Floating AI Orb inside Auth Panel */}
      <motion.div 
        animate={{ y: [0, -10, 0] }}
        transition={{ duration: 5, repeat: Infinity, ease: 'easeInOut' }}
        className="absolute top-12 left-1/2 transform -translate-x-1/2 w-16 h-16 rounded-full flex items-center justify-center opacity-60 pointer-events-none"
      >
        <div className="absolute inset-0 rounded-full bg-gradient-to-br from-primary via-accent to-secondary blur-[2px]"></div>
        <div className="absolute inset-0.5 rounded-full bg-bg-base"></div>
        <Hexagon size={24} className="text-primary fill-primary/15" />
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="w-full max-w-[440px] glass-card p-8 mx-4 z-10 focus-within:shadow-[0_0_50px_rgba(168,85,247,0.1)] relative border border-white/5"
      >
        {/* Brand Header */}
        <div className="text-center mb-8 mt-4">
          <div className="inline-flex items-center justify-center space-x-2.5 mb-2">
            <span className="font-bold text-2xl tracking-wide text-white">Nexus AI</span>
          </div>
          <p className="text-[13px] text-text-muted">
            {isLogin ? 'Enter your details to access your workspace' : 'Create an account to get started'}
          </p>
        </div>

        {error && (
          <motion.div 
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mb-4 p-3.5 rounded-xl border border-secondary/20 bg-secondary/5 text-secondary text-[13px] font-medium"
          >
            {error}
          </motion.div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <AnimatePresence mode="popLayout">
            {!isLogin && (
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className="space-y-1.5"
              >
                <label className="text-[12px] font-bold text-text-muted uppercase tracking-wider block ml-1">Full Name</label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3.5 flex items-center text-text-muted">
                    <User size={16} />
                  </span>
                  <input
                    type="text"
                    placeholder="Alex Developer"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    disabled={loading}
                    className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-11 pr-4 text-[14px] text-white placeholder:text-white/20 focus:outline-none focus:border-primary/50 transition-colors font-medium"
                  />
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <div className="space-y-1.5">
            <label className="text-[12px] font-bold text-text-muted uppercase tracking-wider block ml-1">Email Address</label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3.5 flex items-center text-text-muted">
                <Mail size={16} />
              </span>
              <input
                type="email"
                placeholder="alex@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={loading}
                className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-11 pr-4 text-[14px] text-white placeholder:text-white/20 focus:outline-none focus:border-primary/50 transition-colors font-medium"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[12px] font-bold text-text-muted uppercase tracking-wider block ml-1">Password</label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3.5 flex items-center text-text-muted">
                <Lock size={16} />
              </span>
              <input
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={loading}
                className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-11 pr-4 text-[14px] text-white placeholder:text-white/20 focus:outline-none focus:border-primary/50 transition-colors font-medium"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-primary hover:bg-primary/95 text-white font-semibold text-[14px] py-3.5 rounded-xl flex items-center justify-center shadow-lg shadow-primary/20 transition-all active:scale-[0.98] group mt-6 cursor-pointer"
          >
            {loading ? (
              <Loader2 className="animate-spin mr-2" size={16} />
            ) : (
              <>
                <Sparkles size={15} className="mr-2" />
                <span>{isLogin ? 'Enter Nexus' : 'Create Account'}</span>
                <ArrowRight size={15} className="ml-2 group-hover:translate-x-1 transition-transform" />
              </>
            )}
          </button>
        </form>

        <div className="mt-8 pt-6 border-t border-white/5 text-center">
          <button
            onClick={() => {
              setIsLogin(!isLogin);
              setError('');
            }}
            disabled={loading}
            className="text-[13px] text-text-muted hover:text-white transition-colors font-medium"
          >
            {isLogin ? "Don't have an account? Sign Up" : 'Already have an account? Sign In'}
          </button>
        </div>

      </motion.div>
    </div>
  );
};
