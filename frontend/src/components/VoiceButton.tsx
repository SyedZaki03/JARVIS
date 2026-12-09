import React from 'react';
import { Mic, MicOff } from 'lucide-react';
import { motion } from 'framer-motion';

interface VoiceButtonProps {
  isListening: boolean;
  onToggle: () => void;
}

export const VoiceButton: React.FC<VoiceButtonProps> = ({ isListening, onToggle }) => {
  return (
    <button
      type="button"
      onClick={onToggle}
      className={`relative p-3 rounded-xl border transition-all duration-300 ${
        isListening
          ? 'bg-emerald-500/20 border-emerald-500/60 text-emerald-400 shadow-[0_0_20px_rgba(16,185,129,0.3)]'
          : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-cyan-300 hover:border-cyan-500/40'
      }`}
      title={isListening ? 'Deactivate Voice Listening' : 'Activate voice input (local Faster Whisper)'}
    >
      {isListening ? (
        <>
          <motion.div
            animate={{ scale: [1, 1.3, 1] }}
            transition={{ duration: 1.2, repeat: Infinity, ease: 'easeInOut' }}
            className="absolute inset-0 rounded-xl bg-emerald-500/20 border border-emerald-500/40 pointer-events-none"
          />
          <Mic className="w-5 h-5 relative z-10 animate-pulse text-emerald-400" />
        </>
      ) : (
        <MicOff className="w-5 h-5" />
      )}
    </button>
  );
};
