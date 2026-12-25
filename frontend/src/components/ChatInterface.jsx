import React, { useState, useEffect, useRef } from 'react';
import { Zap, Terminal, Mic, MicOff, Info } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChatService } from '../services/api';
import { FrontendVoiceService } from '../services/voiceService';
import ChatMessage from './ChatMessage';

const ChatInterface = ({
  conversationId,
  onConversationCreated,
  onHistoryRefresh,
  onStateChange,
  voiceEnabled,
}) => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const scrollRef = useRef(null);
  const skipNextLoadRef = useRef(null);
  const conversationIdRef = useRef(conversationId);
  const isTypingRef = useRef(isTyping);
  const voiceEnabledRef = useRef(voiceEnabled);

  useEffect(() => {
    conversationIdRef.current = conversationId;
  }, [conversationId]);

  useEffect(() => {
    isTypingRef.current = isTyping;
  }, [isTyping]);

  useEffect(() => {
    voiceEnabledRef.current = voiceEnabled;
  }, [voiceEnabled]);

  useEffect(() => {
    return () => {
      FrontendVoiceService.stopContinuous();
    };
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  useEffect(() => {
    if (!conversationId) {
      setMessages([]);
      return;
    }
    if (skipNextLoadRef.current === conversationId) {
      skipNextLoadRef.current = null;
      return;
    }

    let cancelled = false;
    ChatService.getConversation(conversationId)
      .then((data) => {
        if (cancelled) return;
        const loaded = (data.messages || []).map((m) => {
          let meta = m.metadata;
          if (typeof meta === 'string') {
            try {
              meta = JSON.parse(meta);
            } catch {
              meta = {};
            }
          }
          return {
            role: m.role,
            content: m.content,
            tools_used: Array.isArray(meta?.tools_used) ? meta.tools_used : [],
          };
        });
        setMessages(loaded);
      })
      .catch(() => {
        if (!cancelled) {
          setMessages([]);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [conversationId]);

  const handleSend = async (val) => {
    const userMsg = val?.trim() || input.trim();
    if (!userMsg || isTypingRef.current) return;

    const activeConvId = conversationIdRef.current;
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMsg }]);
    isTypingRef.current = true;
    setIsTyping(true);
    onStateChange('thinking');

    try {
      const response = await ChatService.sendMessage(userMsg, activeConvId);
      const assistantMsg = response.response;

      if (response.conversation_id && response.conversation_id !== activeConvId) {
        conversationIdRef.current = response.conversation_id;
        skipNextLoadRef.current = response.conversation_id;
        onConversationCreated?.(response.conversation_id);
      } else {
        onHistoryRefresh?.();
      }

      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: assistantMsg,
          tools_used: response.tools_used,
        },
      ]);

      if (voiceEnabledRef.current) {
        onStateChange('speaking');
        await FrontendVoiceService.speak(assistantMsg);
      }
      onStateChange('idle');
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        { role: 'system', content: `NEURAL LINK FAILED: ${error.message}` },
      ]);
      onStateChange('idle');
    } finally {
      isTypingRef.current = false;
      setIsTyping(false);
    }
  };

  const toggleListen = () => {
    if (isListening) {
      FrontendVoiceService.stopContinuous();
      setIsListening(false);
      onStateChange('idle');
      setInput('');
    } else {
      setIsListening(true);
      onStateChange('listening');
      FrontendVoiceService.startContinuous(
        (finalText) => {
          setInput('');
          handleSend(finalText);
        },
        (interimText) => {
          setInput(interimText);
          onStateChange('listening');
        }
      );
    }
  };

  return (
    <div className="w-full h-full flex flex-col gap-6 overflow-hidden">
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto pr-4 space-y-8 scroll-smooth"
        style={{ scrollbarWidth: 'thin' }}
      >
        <AnimatePresence>
          {messages.length === 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="h-full flex flex-col items-center justify-center opacity-20 select-none pointer-events-none"
            >
              <Terminal size={64} className="mb-6 text-cyan-400" />
              <p className="font-mono uppercase tracking-[0.4em] text-sm glow-text">
                Awaiting Neural Sequence...
              </p>
            </motion.div>
          )}
          {messages.map((msg, i) => (
            <ChatMessage key={i} message={msg} />
          ))}
          {isTyping && (
            <div className="flex gap-1.5 p-3 opacity-60">
              <motion.div
                animate={{ scale: [1, 1.5, 1], opacity: [0.3, 1, 0.3] }}
                transition={{ repeat: Infinity, duration: 1 }}
                className="w-1.5 h-1.5 bg-[#00f2ff] rounded-full"
              />
              <motion.div
                animate={{ scale: [1, 1.5, 1], opacity: [0.3, 1, 0.3] }}
                transition={{ repeat: Infinity, duration: 1, delay: 0.2 }}
                className="w-1.5 h-1.5 bg-[#00f2ff] rounded-full"
              />
              <motion.div
                animate={{ scale: [1, 1.5, 1], opacity: [0.3, 1, 0.3] }}
                transition={{ repeat: Infinity, duration: 1, delay: 0.4 }}
                className="w-1.5 h-1.5 bg-[#00f2ff] rounded-full"
              />
            </div>
          )}
        </AnimatePresence>
      </div>

      <motion.div
        initial={{ y: 50, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        className="w-full max-w-4xl mx-auto holographic-panel border border-[#00f2ff]/30 p-2 overflow-hidden mb-4"
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="relative flex items-center p-1"
        >
          <div className="pl-4 pr-2 text-cyan-400/50">
            <Info size={18} />
          </div>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Command input sequence..."
            className="flex-1 bg-transparent border-none text-white px-3 py-4 focus:outline-none font-mono placeholder:text-cyan-500/20 text-[1rem] tracking-wide"
          />

          <div className="flex items-center gap-2 pr-1">
            <button
              type="button"
              onClick={toggleListen}
              aria-label={isListening ? 'Stop listening' : 'Start listening'}
              className={`p-3 rounded-xl transition-all ${
                isListening
                  ? 'bg-red-500/20 text-red-500 animate-pulse'
                  : 'hover:bg-cyan-500/10 text-cyan-500'
              }`}
            >
              {isListening ? <MicOff size={22} /> : <Mic size={22} />}
            </button>

            <button
              type="submit"
              disabled={!input.trim() || isTyping}
              aria-label="Send message"
              className="p-3 rounded-xl bg-cyan-500 text-black shadow-[0_0_15px_rgba(0,242,255,0.4)] hover:shadow-[0_0_25px_rgba(0,242,255,0.6)] transition-all disabled:opacity-30 disabled:shadow-none"
            >
              <Zap size={22} className={isTyping ? 'animate-pulse' : ''} />
            </button>
          </div>
        </form>
      </motion.div>
    </div>
  );
};

export default ChatInterface;
