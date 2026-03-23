
import React from 'react';
import { motion } from 'framer-motion';
import { User, Cpu, Box } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { atomDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

const ChatMessage = ({ message }) => {
    const isUser = message.role === 'user';

    return (
        <motion.div
            initial={{ opacity: 0, x: isUser ? 20 : -20 }}
            animate={{ opacity: 1, x: 0 }}
            className={`flex items-start gap-4 ${isUser ? 'flex-row-reverse' : ''}`}
        >
            <div className={`p-2 rounded-lg border ${isUser ? 'bg-blue-500/10 border-blue-500/30 text-blue-400' : 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400 glow-active'}`}>
                {isUser ? <User size={18} /> : <Cpu size={18} />}
            </div>

            <div className={`max-w-[85%] flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
                <div className={`px-4 py-3 rounded-2xl ${isUser
                        ? 'bg-[#161b22] border border-[#30363d] rounded-tr-none'
                        : 'bg-[#0d1117] border border-[#30363d] rounded-tl-none shadow-xl'
                    }`}>
                    <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{
                            code({ node, inline, className, children, ...props }) {
                                const match = /language-(\w+)/.exec(className || '')
                                return !inline && match ? (
                                    <SyntaxHighlighter
                                        style={atomDark}
                                        language={match[1]}
                                        PreTag="div"
                                        className="rounded-lg my-2 border border-[#30363d]"
                                        {...props}
                                    >
                                        {String(children).replace(/\n$/, '')}
                                    </SyntaxHighlighter>
                                ) : (
                                    <code className={`${className} bg-black/30 px-1.5 py-0.5 rounded text-cyan-400 font-mono text-sm`} {...props}>
                                        {children}
                                    </code>
                                )
                            }
                        }}
                        className="text-[0.95rem] leading-relaxed prose prose-invert max-w-none"
                    >
                        {message.content}
                    </ReactMarkdown>
                </div>

                {message.tools_used && message.tools_used.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-2 text-[10px] font-mono uppercase tracking-wider text-cyan-500/70">
                        {message.tools_used.map((tool, i) => (
                            <span key={i} className="flex items-center gap-1 bg-cyan-500/5 px-2 py-1 rounded border border-cyan-500/20">
                                <Box size={10} /> {tool}
                            </span>
                        ))}
                    </div>
                )}
            </div>
        </motion.div>
    );
};

export default ChatMessage;
