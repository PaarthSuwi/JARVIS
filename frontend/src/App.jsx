
import React, { useState, useEffect } from 'react';
import { Cpu, MessageSquare, Mic, Volume2, Settings, History, Info, Activity } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChatService } from './services/api';
import { FrontendVoiceService } from './services/voiceService';
import ChatInterface from './components/ChatInterface';
import Sidebar from './components/Sidebar';
import NeuralCore3D from './components/NeuralCore3D';
import './index.css';

function App() {
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [jarvisState, setJarvisState] = useState('idle'); // idle, thinking, speaking, listening
  const [voiceEnabled, setVoiceEnabled] = useState(true);

  useEffect(() => {
    loadHistory();
    // Warm up voices
    window.speechSynthesis.getVoices();
  }, []);

  const loadHistory = async () => {
    try {
      const history = await ChatService.listHistory();
      setConversations(history);
      if (history.length > 0 && !activeConvId) {
        setActiveConvId(history[0].id);
      }
    } catch (error) {
      console.error("Failed to load history", error);
    }
  };

  const handleStateChange = (state) => {
    setJarvisState(state);
  };

  const startNewChat = async () => {
    try {
      const newId = await ChatService.startNewConversation();
      setActiveConvId(newId);
      loadHistory();
      setJarvisState('idle');
    } catch (error) {
      console.error("Failed to start new chat", error);
    }
  };

  return (
    <div className="flex h-screen w-screen bg-[#010409] text-[#f0f6fc] overflow-hidden relative">
      {/* Dynamic Background Elements */}
      <div className="absolute inset-0 z-0 pointer-events-none opacity-20">
        {/* Could add more animated canvas elements here */}
      </div>

      <Sidebar
        conversations={conversations}
        activeId={activeConvId}
        onSelect={setActiveConvId}
        onNew={startNewChat}
      />

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col relative z-20 overflow-hidden">
        {/* Top Header */}
        <header className="px-8 py-6 flex justify-between items-center bg-black/10 backdrop-blur-sm border-b border-[#00f2ff]/5">
          <div className="flex items-center gap-4">
            <div className="p-2.5 bg-cyan-500/5 border border-cyan-500/20 rounded-xl glow-active">
              <Cpu size={22} className="text-[#00f2ff]" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-wider gradient-text glow-text uppercase">JARVIS — NEURAL LINK</h1>
              <div className="flex items-center gap-2 mt-0.5">
                <span className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse shadow-[0_0_8px_#00f2ff]"></span>
                <p className="text-[9px] font-mono text-cyan-500/60 uppercase tracking-[0.2em] font-medium">Core [Online] • Model: Gemini Advanced</p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-6">
            <div className="hidden md:flex flex-col items-end gap-1 opacity-60">
              <div className="flex gap-1">
                {[...Array(8)].map((_, i) => (
                  <motion.div key={i} animate={{ height: [4, 12, 4] }} transition={{ duration: 0.5 + i * 0.1, repeat: Infinity }} className="w-1 bg-[#00f2ff]/40 rounded-full" />
                ))}
              </div>
              <span className="text-[8px] font-mono uppercase tracking-widest">Neural Stream</span>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setVoiceEnabled(!voiceEnabled)}
                className={`p-3 rounded-xl border transition-all ${voiceEnabled ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400' : 'bg-white/5 border-white/10 text-white/30'}`}
              >
                {voiceEnabled ? <Volume2 size={18} /> : <div className="relative"><Volume2 size={18} /><div className="absolute inset-0 flex items-center justify-center"><div className="w-full h-0.5 bg-red-500 rotate-45" /></div></div>}
              </button>
            </div>
          </div>
        </header>

        {/* Center Neural Interface */}
        <div className="flex-1 flex flex-col items-center justify-start p-6 md:p-12 gap-8 relative overflow-hidden">
          {/* Central 3D Core Display */}
          <div className="mt-4 py-8 pointer-events-none md:pointer-events-auto w-full max-w-[400px]">
            <NeuralCore3D state={jarvisState} />
          </div>

          {/* Chat Interface Integrated Below */}
          <div className="w-full max-w-5xl h-full flex items-start justify-center overflow-hidden">
            <ChatInterface
              conversationId={activeConvId}
              jarvisState={jarvisState}
              onStateChange={handleStateChange}
              voiceEnabled={voiceEnabled}
            />
          </div>
        </div>

        {/* Foot Stats */}
        <footer className="px-8 py-3 bg-black/20 border-t border-white/5 flex justify-between items-center backdrop-blur-md opacity-40">
          <div className="flex items-center gap-6 text-[10px] font-mono uppercase tracking-widest">
            <span className="flex items-center gap-2"><Activity size={10} /> Link Status: Optimized</span>
            <span className="flex items-center gap-2 text-cyan-400/80">Latency: 42ms</span>
          </div>
          <div className="text-[10px] font-mono text-[#8b949e]">
            SECURE QUANTUM ENCRYPTION [AES-256-GCM]
          </div>
        </footer>
      </main>
    </div>
  );
}

export default App;
