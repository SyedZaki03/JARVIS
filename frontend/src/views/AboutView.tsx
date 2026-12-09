import React from 'react';
import { Bot, Shield, Cpu, Code2, Layers } from 'lucide-react';

export const AboutView: React.FC = () => {
  return (
    <div className="flex-1 p-6 overflow-y-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Bot className="w-6 h-6 text-cyan-400" /> About JARVIS - Windows AI Assistant
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Privacy-focused, modular, local-first Personal AI Assistant built for Windows.
        </p>
      </div>

      {/* Core Highlights Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="glass-panel p-5 rounded-3xl border border-slate-800 space-y-2">
          <Cpu className="w-6 h-6 text-cyan-400" />
          <h3 className="font-bold text-white text-sm font-mono">100% Local First</h3>
          <p className="text-slate-400 text-[11px] leading-relaxed">
            Powered by local LLMs via Ollama. No subscription locks or paid API keys required. Your code and context remain private.
          </p>
        </div>

        <div className="glass-panel p-5 rounded-3xl border border-slate-800 space-y-2">
          <Shield className="w-6 h-6 text-emerald-400" />
          <h3 className="font-bold text-white text-sm font-mono">Strict Permission Model</h3>
          <p className="text-slate-400 text-[11px] leading-relaxed">
            Multi-tier permission policies (`SAFE`, `CONFIRM_REQUIRED`, `DANGEROUS`) guarantee JARVIS never runs dangerous computer actions silently.
          </p>
        </div>

        <div className="glass-panel p-5 rounded-3xl border border-slate-800 space-y-2">
          <Layers className="w-6 h-6 text-violet-400" />
          <h3 className="font-bold text-white text-sm font-mono">12 Decoupled Layers</h3>
          <p className="text-slate-400 text-[11px] leading-relaxed">
            Strict separation across UI, API, Agent, LLM, Tools, Security, Memory, Voice, Vision, and Automation layers.
          </p>
        </div>
      </div>

      {/* Stack Breakdown */}
      <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-4 font-mono text-xs">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Code2 className="w-4 h-4 text-blue-400" /> Technology Stack Specifications
        </h3>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-[11px]">
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">FRONTEND</span>
            <span className="text-cyan-300 font-bold">React 18 + Vite</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">STYLING</span>
            <span className="text-blue-300 font-bold">Tailwind CSS</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">ANIMATIONS</span>
            <span className="text-violet-300 font-bold">Framer Motion</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">BACKEND</span>
            <span className="text-emerald-300 font-bold">Python FastAPI</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">AI ENGINE</span>
            <span className="text-amber-300 font-bold">Ollama (llama3.2)</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">DATABASE</span>
            <span className="text-pink-300 font-bold">MongoDB Motor</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">VOICE</span>
            <span className="text-sky-300 font-bold">Faster Whisper STT / Windows SAPI TTS</span>
          </div>
          <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-slate-500 block text-[10px]">AUTOMATION</span>
            <span className="text-rose-300 font-bold">Playwright & pywinauto</span>
          </div>
        </div>
      </div>
    </div>
  );
};
