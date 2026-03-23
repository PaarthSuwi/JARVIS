
import React, { useState } from 'react';
import { Plus, MessageSquare, History, Settings, LogOut, Terminal, Layers } from 'lucide-react';
import { motion } from 'framer-motion';

const Sidebar = ({ conversations, activeId, onSelect, onNew }) => {
    return (
        <aside className="w-80 h-full bg-[#0d1117]/40 backdrop-blur-2xl border-r border-[#00f2ff]/10 flex flex-col p-6 z-30 shadow-[10px_0_30px_rgba(0,0,0,0.5)]">
            {/* Branding */}
            <div className="flex items-center gap-4 mb-10 px-2">
                <div className="w-10 h-10 rounded-full border border-cyan-400/30 flex items-center justify-center bg-cyan-400/5">
                    <Terminal size={20} className="text-cyan-400" />
                </div>
                <div>
                    <h2 className="text-sm font-bold tracking-widest text-[#f0f6fc] uppercase glow-text">JARVIS</h2>
                    <p className="text-[8px] font-mono text-cyan-500/50 uppercase tracking-[0.3em]">Quantum Agent</p>
                </div>
            </div>

            <button
                onClick={onNew}
                className="tech-button w-full mb-10 justify-center py-4 border-[#00f2ff]/40 bg-cyan-500/5 text-cyan-400 flicker-on-hover"
            >
                <Plus size={18} /> INITIALIZE NEW LOG
            </button>

            <div className="flex-1 overflow-y-auto space-y-3 custom-scroll">
                <p className="text-[9px] font-mono uppercase tracking-[0.2em] text-[#8b949e] px-2 mb-4 flex items-center gap-2">
                    <Layers size={10} /> NEURAL ARCHIVE
                </p>
                {conversations.map((conv) => (
                    <motion.button
                        key={conv.id}
                        onClick={() => onSelect(conv.id)}
                        whileHover={{ x: 5 }}
                        className={`w-full text-left px-4 py-4 rounded-2xl flex items-center gap-4 transition-all sidebar-item group ${activeId === conv.id
                                ? 'active bg-cyan-500/10 border border-[#00f2ff]/30 text-[#f0f6fc]'
                                : 'hover:bg-white/5 text-[#8b949e] border border-transparent'
                            }`}
                    >
                        <div className={`p-1.5 rounded-lg border transition-colors ${activeId === conv.id ? 'bg-cyan-500/20 border-cyan-500/40 text-cyan-400' : 'bg-transparent border-transparent group-hover:bg-white/5'}`}>
                            <MessageSquare size={16} />
                        </div>
                        <span className="truncate text-[0.85rem] font-medium tracking-tight">
                            {conv.title || `LOG [${conv.id.substring(0, 8)}]`}
                        </span>
                    </motion.button>
                ))}
            </div>

            <div className="pt-6 border-t border-white/5 space-y-3 mt-4">
                <button className="w-full flex items-center gap-4 px-4 py-3 text-[11px] font-mono uppercase tracking-widest text-[#8b949e] hover:text-[#00f2ff] hover:bg-cyan-500/5 transition-all rounded-xl">
                    <History size={16} /> Extended Logs
                </button>
                <button className="w-full flex items-center gap-4 px-4 py-3 text-[11px] font-mono uppercase tracking-widest text-[#8b949e] hover:text-[#00f2ff] hover:bg-cyan-500/5 transition-all rounded-xl">
                    <Settings size={16} /> Protocols
                </button>
            </div>
        </aside>
    );
};

export default Sidebar;
