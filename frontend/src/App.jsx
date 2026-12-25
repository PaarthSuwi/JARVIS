import React, { useState, useEffect, useCallback } from 'react';
import { Cpu, Volume2, Activity } from 'lucide-react';
import { motion } from 'framer-motion';
import { ChatService } from './services/api';
import ChatInterface from './components/ChatInterface';
import Sidebar from './components/Sidebar';
import NeuralCore3D from './components/NeuralCore3D';
import './index.css';

function App() {
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [jarvisState, setJarvisState] = useState('idle'); // idle, thinking, speaking, listening
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [systemStatus, setSystemStatus] = useState({
    online: false,
    provider: 'offline',
    model: 'jarvis-offline',
  });

  const loadHistory = useCallback(async () => {
    try {
      const history = await ChatService.listHistory();
      setConversations(history);
      setActiveConvId((prev) => prev || (history.length > 0 ? history[0].id : null));
    } catch (error) {
      console.error('Failed to load history', error);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    ChatService.listHistory()
      .then((history) => {
        if (cancelled) return;
        setConversations(history);
        setActiveConvId((prev) => prev || (history.length > 0 ? history[0].id : null));
      })
      .catch((error) => {
        console.error('Failed to load history', error);
      });
    ChatService.getHealth()
      .then((health) => {
        if (cancelled) return;
        setSystemStatus({
          online: health.status === 'ok',
          provider: health.provider || 'local',
          model: health.model || 'jarvis-offline',
        });
      })
      .catch(() => {
        if (!cancelled) {
          setSystemStatus((prev) => ({ ...prev, online: false }));
        }
      });
    window.speechSynthesis?.getVoices?.();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleStateChange = (state) => {
    setJarvisState(state);
  };

  const handleConversationCreated = (newId) => {
    setActiveConvId(newId);
    loadHistory();
  };

  const startNewChat = async () => {
    try {
      const newId = await ChatService.startNewConversation();
      setActiveConvId(newId);
      loadHistory();
      setJarvisState('idle');
    } catch (error) {
      console.error('Failed to start new chat', error);
    }
  };

  return (
    <div className="flex h-screen w-screen bg-[#010409] text-[#f0f6fc] overflow-hidden relative">
      <div className="absolute inset-0 z-0 pointer-events-none opacity-20" />

      <Sidebar
        conversations={conversations}
        activeId={activeConvId}
        onSelect={setActiveConvId}
        onNew={startNewChat}
      />

      <main className="flex-1 flex flex-col relative z-20 overflow-hidden">
        <header className="px-8 py-6 flex justify-between items-center bg-black/10 backdrop-blur-sm border-b border-[#00f2ff]/5">
          <div className="flex items-center gap-4">
            <div className="p-2.5 bg-cyan-500/5 border border-cyan-500/20 rounded-xl glow-active">
              <Cpu size={22} className="text-[#00f2ff]" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-wider gradient-text glow-text uppercase">
                JARVIS — NEURAL LINK
              </h1>
              <div className="flex items-center gap-2 mt-0.5">
                <span
                  className={`w-2 h-2 rounded-full animate-pulse ${
                    systemStatus.online
                      ? 'bg-cyan-500 shadow-[0_0_8px_#00f2ff]'
                      : 'bg-amber-400 shadow-[0_0_8px_#fbbf24]'
                  }`}
                />
                <p className="text-[9px] font-mono text-cyan-500/60 uppercase tracking-[0.2em] font-medium">
                  Core [{systemStatus.online ? 'Online' : 'Offline'}] • {systemStatus.provider}/{systemStatus.model}
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-6">
            <div className="hidden md:flex flex-col items-end gap-1 opacity-60">
              <div className="flex gap-1">
                {[...Array(8)].map((_, i) => (
                  <motion.div
                    key={i}
                    animate={{ height: [4, 12, 4] }}
                    transition={{ duration: 0.5 + i * 0.1, repeat: Infinity }}
                    className="w-1 bg-[#00f2ff]/40 rounded-full"
                  />
                ))}
              </div>
              <span className="text-[8px] font-mono uppercase tracking-widest">Neural Stream</span>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setVoiceEnabled(!voiceEnabled)}
                aria-label={voiceEnabled ? 'Mute voice output' : 'Enable voice output'}
                className={`p-3 rounded-xl border transition-all ${
                  voiceEnabled
                    ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400'
                    : 'bg-white/5 border-white/10 text-white/30'
                }`}
              >
                {voiceEnabled ? (
                  <Volume2 size={18} />
                ) : (
                  <div className="relative">
                    <Volume2 size={18} />
                    <div className="absolute inset-0 flex items-center justify-center">
                      <div className="w-full h-0.5 bg-red-500 rotate-45" />
                    </div>
                  </div>
                )}
              </button>
            </div>
          </div>
        </header>

        <div className="flex-1 flex flex-col items-center justify-start px-6 pt-4 pb-6 md:px-12 gap-4 relative overflow-hidden min-h-0">
          <div className="h-48 shrink-0 pointer-events-none md:pointer-events-auto w-full max-w-[360px]">
            <NeuralCore3D state={jarvisState} />
          </div>

          <div className="w-full max-w-5xl flex-1 min-h-0 flex items-start justify-center overflow-hidden">
            <ChatInterface
              conversationId={activeConvId}
              onConversationCreated={handleConversationCreated}
              onHistoryRefresh={loadHistory}
              onStateChange={handleStateChange}
              voiceEnabled={voiceEnabled}
            />
          </div>
        </div>

        <footer className="px-8 py-3 bg-black/20 border-t border-white/5 flex justify-between items-center backdrop-blur-md opacity-40">
          <div className="flex items-center gap-6 text-[10px] font-mono uppercase tracking-widest">
            <span className="flex items-center gap-2">
              <Activity size={10} /> Link Status: {systemStatus.online ? 'Optimized' : 'Disconnected'}
            </span>
            <span className="flex items-center gap-2 text-cyan-400/80">
              State: {jarvisState}
            </span>
          </div>
          <div className="text-[10px] font-mono text-[#8b949e]">
            JARVIS LOCAL &amp; BYOK RUNTIME
          </div>
        </footer>
      </main>
    </div>
  );
}

export default App;
