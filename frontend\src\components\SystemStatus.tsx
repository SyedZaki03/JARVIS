import React, { useEffect, useState } from 'react';
import { useJarvis } from '../context/JarvisContext';
import { getLocalAIHealth, LocalAIHealthResponse } from '../services/api';
import {
  Cpu,
  HardDrive,
  Activity,
  Wifi,
  Clock
} from 'lucide-react';

export const SystemStatus: React.FC = () => {
  const { systemMetrics } = useJarvis();
  const [localAI, setLocalAI] = useState<LocalAIHealthResponse['ollama'] | null>(null);

  useEffect(() => {
    let active = true;
    const refresh = async () => {
      try {
        const health = await getLocalAIHealth();
        if (active) setLocalAI(health.ollama);
      } catch {
        if (active) setLocalAI(null);
      }
    };
    void refresh();
    const timer = window.setInterval(refresh, 15000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);

  return (
    <div className="glass-panel p-4 rounded-2xl border border-slate-800/80 space-y-4">
      {/* Panel Header & Explicit Telemetry Notice */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800/80">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-400" />
          <h3 className="text-xs font-semibold font-mono text-slate-200 uppercase tracking-wider">
            Hardware Telemetry Panel
          </h3>
        </div>
        <span className={`text-[9px] font-mono px-2 py-0.5 rounded border font-bold flex items-center gap-1.5 ${
          systemMetrics.isBackendConnected
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
            : 'bg-amber-500/10 border-amber-500/30 text-amber-300'
        }`}>
          <span className={`w-2 h-2 rounded-full ${systemMetrics.isBackendConnected ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
          {systemMetrics.isBackendConnected ? 'LIVE HARDWARE STREAM' : 'OFFLINE TELEMETRY'}
        </span>
      </div>

      <p className="text-[11px] text-slate-400 leading-tight font-sans">
        Real-time telemetry stream sampling Windows host hardware (CPU, RAM, Disk, Net) via <code className="text-cyan-400 font-mono">psutil</code>.
      </p>

      <div className={`rounded-xl border px-3 py-2.5 text-[11px] font-mono ${
        localAI?.ready
          ? 'border-emerald-500/30 bg-emerald-500/5 text-emerald-300'
          : 'border-amber-500/30 bg-amber-500/5 text-amber-200'
      }`}>
        <div className="flex items-center justify-between gap-2">
          <span>LOCAL AI · {localAI?.ready ? 'READY OFFLINE' : 'NOT READY'}</span>
          <span className="text-slate-400">{localAI?.default_model || 'checking Ollama…'}</span>
        </div>
        {!localAI?.ready && (
          <p className="mt-1 text-slate-400 font-sans">
            {localAI?.online
              ? `Model missing. Install it locally with: ollama pull ${localAI.default_model}`
              : 'Start Ollama to enable local chat. JARVIS does not need internet when the model is installed.'}
          </p>
        )}
      </div>
      {localAI?.online && (
        <div className="rounded-lg border border-slate-800/80 bg-slate-950/40 px-3 py-2 text-[9px] font-mono text-slate-400 flex flex-wrap gap-x-4 gap-y-1">
          <span>CODE · {localAI.model_routing.coding.model} {localAI.model_routing.coding.installed ? 'READY' : 'MISSING'}</span>
          <span>GENERAL · {localAI.model_routing.general.model} {localAI.model_routing.general.installed ? 'READY' : 'MISSING'}</span>
          <span>DEFAULT · {localAI.model_routing.default.model}</span>
        </div>
      )}

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs font-mono">
        {/* CPU Metric */}
        <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span className="flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-cyan-400" /> CPU Load
            </span>
            <span className="text-cyan-400 font-bold">{systemMetrics.cpuUsage}%</span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
            <div className="bg-cyan-400 h-full rounded-full transition-all duration-500" style={{ width: `${systemMetrics.cpuUsage}%` }} />
          </div>
        </div>

        {/* RAM Metric */}
        <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span className="flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-violet-400" /> RAM Memory
            </span>
            <span className="text-violet-400 font-bold">
              {systemMetrics.ramUsageGB} / {systemMetrics.ramTotalGB} GB
            </span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
            <div
              className="bg-violet-400 h-full rounded-full transition-all duration-500"
              style={{ width: `${systemMetrics.ramTotalGB > 0 ? (systemMetrics.ramUsageGB / systemMetrics.ramTotalGB) * 100 : 0}%` }}
            />
          </div>
        </div>

        {/* GPU Metric */}
        <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span className="flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-emerald-400" /> GPU Estimate
            </span>
            <span className="text-emerald-400 font-bold">{systemMetrics.gpuUsage}%</span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
            <div className="bg-emerald-400 h-full rounded-full transition-all duration-500" style={{ width: `${systemMetrics.gpuUsage}%` }} />
          </div>
          <div className="text-[9px] text-slate-500 font-sans">{systemMetrics.gpuName}</div>
        </div>

        {/* Storage Metric */}
        <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span className="flex items-center gap-1.5">
              <HardDrive className="w-3.5 h-3.5 text-amber-400" /> Storage
            </span>
            <span className="text-amber-400 font-bold">
              {systemMetrics.storageUsedGB} / {systemMetrics.storageTotalGB} GB
            </span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
            <div
              className="bg-amber-400 h-full rounded-full transition-all duration-500"
              style={{ width: `${systemMetrics.storageTotalGB > 0 ? (systemMetrics.storageUsedGB / systemMetrics.storageTotalGB) * 100 : 0}%` }}
            />
          </div>
        </div>

        {/* Network Metric */}
        <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span className="flex items-center gap-1.5">
              <Wifi className="w-3.5 h-3.5 text-blue-400" /> Network
            </span>
            <span className="text-blue-400 font-bold">{systemMetrics.networkKbps} Kbps</span>
          </div>
          <div className="text-[10px] text-slate-500 font-sans truncate">
            Local Subnet Active
          </div>
        </div>

        {/* Uptime Metric */}
        <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span className="flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-rose-400" /> System Uptime
            </span>
            <span className="text-rose-400 font-bold">{systemMetrics.uptimeHours} hrs</span>
          </div>
          <div className="text-[10px] text-slate-500 font-sans truncate">
            Windows Host Healthy
          </div>
        </div>
      </div>
    </div>
  );
};
