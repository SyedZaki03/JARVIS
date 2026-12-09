import React from 'react';
import { motion } from 'framer-motion';
import { JarvisState } from '../types/jarvis';
import { Shield, Sparkles, Mic, Activity, AlertOctagon, Volume2, Scan } from 'lucide-react';

interface JarvisCoreProps {
  state: JarvisState;
}

const stateConfig: Record<JarvisState, {
  label: string;
  color: string;
  glow: string;
  border: string;
  bgGradient: string;
  icon: React.ComponentType<{ className?: string }>;
  speed: number;
}> = {
  idle: {
    label: 'IDLE',
    color: 'text-cyan-400',
    glow: 'shadow-[0_0_50px_rgba(6,182,212,0.25)]',
    border: 'border-cyan-500/30',
    bgGradient: 'from-cyan-500/10 via-blue-500/5 to-transparent',
    icon: Sparkles,
    speed: 12,
  },
  BACKGROUND_IDLE: {
    label: 'BG LISTEN',
    color: 'text-indigo-400',
    glow: 'shadow-[0_0_60px_rgba(99,102,241,0.3)]',
    border: 'border-indigo-500/40',
    bgGradient: 'from-indigo-500/15 via-purple-500/10 to-transparent',
    icon: Mic,
    speed: 10,
  },
  listening: {
    label: 'LISTENING',
    color: 'text-emerald-400',
    glow: 'shadow-[0_0_70px_rgba(16,185,129,0.4)]',
    border: 'border-emerald-500/50',
    bgGradient: 'from-emerald-500/20 via-teal-500/10 to-transparent',
    icon: Mic,
    speed: 4,
  },
  thinking: {
    label: 'THINKING',
    color: 'text-violet-400',
    glow: 'shadow-[0_0_70px_rgba(139,92,246,0.4)]',
    border: 'border-violet-500/50',
    bgGradient: 'from-violet-500/20 via-purple-500/10 to-transparent',
    icon: Activity,
    speed: 6,
  },
  executing: {
    label: 'EXECUTING',
    color: 'text-amber-400',
    glow: 'shadow-[0_0_70px_rgba(245,158,11,0.4)]',
    border: 'border-amber-500/50',
    bgGradient: 'from-amber-500/20 via-orange-500/10 to-transparent',
    icon: Shield,
    speed: 3,
  },
  speaking: {
    label: 'SPEAKING',
    color: 'text-blue-400',
    glow: 'shadow-[0_0_70px_rgba(59,130,246,0.45)]',
    border: 'border-blue-500/50',
    bgGradient: 'from-blue-500/20 via-cyan-500/10 to-transparent',
    icon: Volume2,
    speed: 5,
  },
  ANALYZING_SCREEN: {
    label: 'ANALYZING SCREEN',
    color: 'text-teal-400',
    glow: 'shadow-[0_0_80px_rgba(20,184,166,0.5)]',
    border: 'border-teal-500/60',
    bgGradient: 'from-teal-500/25 via-emerald-500/15 to-transparent',
    icon: Scan,
    speed: 3,
  },
  error: {
    label: 'SYSTEM ERROR',
    color: 'text-rose-400',
    glow: 'shadow-[0_0_80px_rgba(244,63,94,0.5)]',
    border: 'border-rose-500/60',
    bgGradient: 'from-rose-500/25 via-red-500/15 to-transparent',
    icon: AlertOctagon,
    speed: 2,
  },
};

export const JarvisCore: React.FC<JarvisCoreProps> = ({ state }) => {
  const current = stateConfig[state] || stateConfig.idle;
  const StateIcon = current.icon;

  return (
    <div
      className="relative flex flex-col items-center justify-center py-4"
    >
      {/* Outer Glow Backdrop */}
      <div
        className={`reactor-halo absolute w-80 h-80 rounded-full blur-2xl transition-all duration-700 pointer-events-none`}
      />

      {/* Main Interactive Core Container */}
      <div className="relative w-56 h-56 sm:w-64 sm:h-64 flex items-center justify-center">
        {/* Outer Revolving Dash Ring */}
        <motion.svg
          animate={{ rotate: 360 }}
          transition={{ duration: current.speed * 2, repeat: Infinity, ease: 'linear' }}
          className="absolute inset-0 w-full h-full text-slate-800/80"
          viewBox="0 0 200 200"
        >
          <circle
            cx="100"
            cy="100"
            r="94"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeDasharray="4 8 12 8"
          />
        </motion.svg>

        {/* Counter-rotating Arc Ring */}
        <motion.svg
          animate={{ rotate: -360 }}
          transition={{ duration: current.speed, repeat: Infinity, ease: 'linear' }}
          className={`absolute inset-2 w-[calc(100%-16px)] h-[calc(100%-16px)] ${current.color}`}
          viewBox="0 0 200 200"
        >
          <circle
            cx="100"
            cy="100"
            r="86"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeDasharray="40 120 20 60"
            strokeLinecap="round"
            className="opacity-70"
          />
        </motion.svg>

        {/* Pulsing Core Sphere Border */}
        <motion.div
          animate={
            state === 'error'
              ? { scale: [1, 1.05, 0.95, 1], x: [0, -3, 3, 0] }
              : { scale: [1, 1.04, 1] }
          }
          transition={{ duration: state === 'listening' ? 1 : 2.5, repeat: Infinity, ease: 'easeInOut' }}
          className={`reactor-state-glow w-40 h-40 sm:w-44 sm:h-44 rounded-full border ${current.border} glass-panel flex flex-col items-center justify-center transition-all duration-500 relative z-10`}
        >
          {/* Inner Audio Wave Visualizer Simulation when speaking / listening */}
          {(state === 'speaking' || state === 'listening') && (
            <div className="absolute inset-0 flex items-center justify-center gap-1 opacity-40 pointer-events-none">
              {[0.4, 0.8, 1, 0.6, 0.9, 0.5, 0.7].map((height, i) => (
                <motion.div
                  key={i}
                  animate={{ height: ['20%', `${height * 70}%`, '20%'] }}
                  transition={{ duration: 0.6 + i * 0.1, repeat: Infinity, ease: 'easeInOut' }}
                  className={`w-1 rounded-full ${state === 'listening' ? 'bg-emerald-400' : 'bg-blue-400'}`}
                />
              ))}
            </div>
          )}

          {/* Central Icon */}
          <div className="reactor-center w-[4.5rem] h-[4.5rem] rounded-full border border-amber-100/80 flex items-center justify-center mb-2 relative z-20">
            <StateIcon className="w-7 h-7 text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.9)] animate-pulse" />
          </div>

          {/* State Text Label */}
          <span className={`text-xs font-mono font-bold tracking-widest ${current.color} relative z-20`}>
            {current.label}
          </span>
          <span className="text-[10px] text-slate-400 font-mono mt-0.5 relative z-20">
            JARVIS CORE
          </span>
        </motion.div>
      </div>

      <span className="mt-3 text-[10px] font-mono text-amber-200/60 tracking-[0.24em] uppercase">
        Local intelligence core
      </span>
    </div>
  );
};
