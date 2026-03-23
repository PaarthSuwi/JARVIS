
import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';

const QuantumOrb = ({ state = 'idle' }) => {
    // states: idle, thinking, speaking, listening

    const colors = {
        idle: 'rgba(0, 242, 255, 0.4)',
        thinking: 'rgba(112, 0, 255, 0.6)',
        speaking: 'rgba(0, 112, 243, 0.6)',
        listening: 'rgba(255, 0, 128, 0.6)'
    };

    const currentColor = colors[state] || colors.idle;

    return (
        <div className="relative w-64 h-64 flex items-center justify-center">
            {/* Outer Rings */}
            <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 10, repeat: Infinity, ease: "linear" }}
                className="absolute w-full h-full border-2 border-dashed border-cyan-500/20 rounded-full"
            />
            <motion.div
                animate={{ rotate: -360 }}
                transition={{ duration: 15, repeat: Infinity, ease: "linear" }}
                className="absolute w-4/5 h-4/5 border border-cyan-500/10 rounded-full shadow-[0_0_20px_rgba(0,242,255,0.1)]"
            />

            {/* Core Orb */}
            <motion.div
                animate={{
                    scale: state === 'idle' ? [1, 1.05, 1] : [1, 1.2, 1],
                    boxShadow: [
                        `0 0 20px ${currentColor}`,
                        `0 0 60px ${currentColor}`,
                        `0 0 20px ${currentColor}`
                    ]
                }}
                transition={{
                    duration: state === 'idle' ? 3 : 1.5,
                    repeat: Infinity,
                    ease: "easeInOut"
                }}
                className="relative w-32 h-32 rounded-full bg-gradient-to-br from-white/10 to-transparent backdrop-blur-3xl border border-white/20 flex items-center justify-center overflow-hidden"
            >
                {/* Internal Glow/Particles */}
                <div className="absolute inset-0 bg-radial-gradient from-cyan-500/20 to-transparent" />

                {/* Animated Inner Core */}
                <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 5, repeat: Infinity, ease: "linear" }}
                    className="w-16 h-16 border-t-2 border-b-2 border-cyan-400 rounded-full opacity-60"
                />

                {/* Center Point */}
                <div className="absolute w-4 h-4 bg-white rounded-full blur-[2px] shadow-[0_0_15px_white]" />
            </motion.div>

            {/* Interaction Waves (Hidden in Idle) */}
            {(state === 'speaking' || state === 'listening') && (
                <AnimateWaves color={currentColor} />
            )}
        </div>
    );
};

const AnimateWaves = ({ color }) => (
    <div className="absolute inset-0 flex items-center justify-center">
        {[...Array(3)].map((_, i) => (
            <motion.div
                key={i}
                initial={{ opacity: 0.5, scale: 0.8 }}
                animate={{ opacity: 0, scale: 2 }}
                transition={{ duration: 2, repeat: Infinity, delay: i * 0.6, ease: "easeOut" }}
                className="absolute w-48 h-48 border border-white/20 rounded-full"
                style={{ borderColor: color }}
            />
        ))}
    </div>
);

export default QuantumOrb;
