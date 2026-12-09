import React, { useState, useEffect } from 'react';
import { useJarvis } from '../context/JarvisContext';
import {
  Menu,
  Clock,
  Server,
  Terminal,
  WifiOff,
  Mic,
  OctagonAlert,
  ShieldAlert
} from 'lucide-react';

export const TopBar: React.FC = () => {
  const {
    jarvisState,
    isSidebarCollapsed,
    setIsSidebarCollapsed,
    systemMetrics,
    isWakeWordListening,
    toggleWakeWordListening,
    isKillSwitchActive,
    toggleKillSwitch,
    triggerEmergencyStop
  } = useJarvis();

  const [currentTime, setCurrentTime] = useState<string>('');

  useEffect(() => {
    const updateClock = () => {
      const now = new Date();
      setCurrentTime(
        now.toLocaleTimeString('en-US', {
          hour12: false,
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
        })
      );
    };
    updateClock();
    const interval = setInterval(updateClock, 1000);
    return () => clearInterval(interval);
  }, []);

  const getStateBadgeStyle = () => {
    switch (jarvisState) {
      case 'BACKGROUND_IDLE':
        return 'bg-indigo-500/20 text-indigo-400 border-indigo-500/40';
      case 'listening':
        return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40';
      case 'thinking':
        return 'bg-violet-500/20 text-violet-400 border-violet-500/40';
      case 'executing':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/40';
      case 'speaking':
        return 'bg-blue-500/20 text-blue-400 border-blue-500/40';
      case 'ANALYZING_SCREEN':
        return 'bg-teal-500/20 text-teal-400 border-teal-500/40';
      case 'error':
        return 'bg-rose-500/20 text-rose-400 border-rose-500/40';
      default:
        return 'bg-cyan-500/20 text-cyan-400 border-cyan-500/40';
    }
  };

  return (
    <header className="h-16 border-b border-slate-800/80 glass-panel px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30">
      {/* Left: Sidebar Toggle & Brand Title */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
          className="p-2 rounded-xl bg-slate-900 border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-400 transition-all"
          title="Toggle Navigation Sidebar"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-red-500/10 border border-amber-500/30 text-amber-300 shadow-[0_0_15px_rgba(245,185,66,0.2)]">
            <Terminal className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-extrabold text-base tracking-wider text-white">JARVIS</h1>
              <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full border uppercase font-bold ${getStateBadgeStyle()}`}>
                {jarvisState}
              </span>
            </div>
            <p className="text-[10px] text-slate-500 font-mono hidden sm:block tracking-[0.16em] uppercase">Local intelligence · Windows</p>
          </div>
        </div>
      </div>

      {/* Right: Emergency Controls, Kill Switch, Telemetry & Live Clock */}
      <div className="flex items-center gap-2 sm:gap-3 text-xs font-mono">
        {/* Visible STOP JARVIS Emergency Control Button */}
        <button
          onClick={() => triggerEmergencyStop()}
          className="px-2.5 sm:px-3 py-1.5 rounded-xl bg-rose-600/90 hover:bg-rose-500 text-white font-semibold flex items-center gap-1.5 transition-colors"
          title="STOP JARVIS: Instantly halt active tasks and dev servers safely"
        >
          <OctagonAlert className="w-4 h-4 text-white" />
          <span className="hidden sm:inline">Stop</span>
        </button>

        {/* Automation control */}
        <button
          onClick={() => toggleKillSwitch()}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl border transition-all ${
            isKillSwitchActive
              ? 'bg-rose-500/20 border-rose-500/60 text-rose-300 font-bold shadow-[0_0_15px_rgba(244,63,94,0.3)]'
              : 'bg-slate-900 border-slate-800 text-slate-300 hover:border-amber-500/40'
          }`}
          title={isKillSwitchActive ? 'Automation is paused. Click to resume.' : 'Automation is on. Click to pause.'}
        >
          <ShieldAlert className={`w-4 h-4 ${isKillSwitchActive ? 'text-rose-400' : 'text-slate-400'}`} />
          <span className="hidden xl:inline text-[11px]">Automation</span>
          <span className="font-semibold text-[11px]">{isKillSwitchActive ? 'Paused' : 'On'}</span>
        </button>

        {/* Wake-Word Listening Toggle Badge */}
        <button
          onClick={() => toggleWakeWordListening()}
          className={`hidden md:flex items-center gap-2 px-3 py-1.5 rounded-xl border transition-all ${
            isWakeWordListening
              ? 'bg-indigo-500/20 border-indigo-500/50 text-indigo-300 shadow-[0_0_15px_rgba(99,102,241,0.2)]'
              : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
          }`}
          title="Toggle hands-free wake word listening"
        >
          <Mic className={`w-4 h-4 ${isWakeWordListening ? 'text-indigo-400 animate-pulse' : 'text-slate-400'}`} />
          <span className="hidden xl:inline">Wake word</span>
          <span className="font-semibold">{isWakeWordListening ? 'On' : 'Off'}</span>
        </button>

        {/* Real FastAPI Backend Health Status Indicator */}
        <div
          className={`hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl border transition-all ${
            systemMetrics.isBackendConnected
              ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-300 shadow-[0_0_15px_rgba(16,185,129,0.15)]'
              : 'bg-rose-500/10 border-rose-500/40 text-rose-300'
          }`}
          title={systemMetrics.isBackendConnected ? 'JARVIS is ready' : 'JARVIS backend is offline'}
        >
          <Server className={`w-4 h-4 ${systemMetrics.isBackendConnected ? 'text-emerald-400' : 'text-rose-400'}`} />
          {systemMetrics.isBackendConnected ? (
            <span className="font-bold flex items-center gap-1 text-emerald-400">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
              ONLINE
            </span>
          ) : (
            <span className="font-bold flex items-center gap-1 text-rose-400">
              <WifiOff className="w-3.5 h-3.5 text-rose-400" />
              OFFLINE
            </span>
          )}
        </div>

        {/* Live Clock Display */}
        <div className="hidden xl:flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-slate-900/90 border border-slate-800 text-cyan-300 font-semibold shadow-inner">
          <Clock className="w-4 h-4 text-cyan-400 animate-pulse" />
          <span>{currentTime || '00:00:00'}</span>
        </div>
      </div>
    </header>
  );
};

