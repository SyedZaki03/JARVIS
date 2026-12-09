import React from 'react';
import { useJarvis } from '../context/JarvisContext';
import { ChatPanel } from '../components/ChatPanel';
import { CommandInput } from '../components/CommandInput';
import { Activity, ArrowDown, CheckSquare, HardDrive, MessageSquare } from 'lucide-react';

export const DashboardView: React.FC = () => {
  const { jarvisState, assistantTasks, systemMetrics, setActiveTab } = useJarvis();
  const activeTasks = assistantTasks.filter((task) => task.status === 'TODO' || task.status === 'IN_PROGRESS').length;

  return (
    <div className="flex-1 min-h-0 flex flex-col max-w-6xl w-full mx-auto px-4 sm:px-6 py-4 sm:py-6 gap-4">
      <header className="flex items-center justify-between gap-3 shrink-0">
        <div>
          <h2 className="text-lg sm:text-xl font-semibold text-white">What can I help with?</h2>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">Ask naturally. JARVIS picks the right local model and asks before actions that need approval.</p>
        </div>
        <div className="hidden sm:flex items-center gap-2 text-xs text-slate-400">
          <span className={`w-2 h-2 rounded-full ${systemMetrics.isBackendConnected ? 'bg-emerald-400' : 'bg-amber-400'}`} />
          {systemMetrics.isBackendConnected ? 'Ready' : 'Connecting'}
        </div>
      </header>

      <section aria-label="Conversation" className="flex-1 min-h-[240px] flex flex-col overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-950/40">
        <ChatPanel />
      </section>

      {jarvisState === 'idle' && (
        <div className="flex flex-wrap items-center gap-2 shrink-0" aria-label="Helpful destinations">
          <span className="text-[11px] text-slate-500 mr-1">Quick access</span>
          <button onClick={() => setActiveTab('tasks')} className="inline-flex items-center gap-1.5 rounded-full border border-slate-800 px-3 py-1.5 text-xs text-slate-300 hover:border-amber-400/40 hover:text-amber-200 transition-colors">
            <CheckSquare className="w-3.5 h-3.5" /> Tasks ({activeTasks})
          </button>
          <button onClick={() => setActiveTab('system')} className="inline-flex items-center gap-1.5 rounded-full border border-slate-800 px-3 py-1.5 text-xs text-slate-300 hover:border-amber-400/40 hover:text-amber-200 transition-colors">
            <HardDrive className="w-3.5 h-3.5" /> System
          </button>
          <button onClick={() => setActiveTab('conversations')} className="inline-flex items-center gap-1.5 rounded-full border border-slate-800 px-3 py-1.5 text-xs text-slate-300 hover:border-amber-400/40 hover:text-amber-200 transition-colors">
            <MessageSquare className="w-3.5 h-3.5" /> Conversation history
          </button>
          <span className="ml-auto hidden lg:inline-flex items-center gap-1.5 text-[11px] text-slate-500"><Activity className="w-3 h-3" /> Local assistant · {jarvisState}</span>
        </div>
      )}

      <div className="shrink-0 rounded-2xl border border-slate-800/80 bg-slate-900/70 p-2 sm:p-3">
        <CommandInput />
        <div className="hidden sm:flex items-center justify-between px-2 pt-2 text-[10px] text-slate-500">
          <span>Enter to send · Use the microphone for voice</span>
          <span className="inline-flex items-center gap-1"><ArrowDown className="w-3 h-3" /> Approval required for sensitive actions</span>
        </div>
      </div>
    </div>
  );
};
