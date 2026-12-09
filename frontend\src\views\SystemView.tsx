import React from 'react';
import { useJarvis } from '../context/JarvisContext';
import { SystemStatus } from '../components/SystemStatus';
import { HardDrive, Server, RefreshCw } from 'lucide-react';

export const SystemView: React.FC = () => {
  const { systemMetrics } = useJarvis();

  return (
    <div className="flex-1 p-6 overflow-y-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <HardDrive className="w-6 h-6 text-cyan-400" /> System Hardware & API Telemetry
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Real-time server health status, local model server connections, and system specs.
          </p>
        </div>

        <button className="px-4 py-2 rounded-xl bg-slate-900 border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-400 text-xs font-mono transition-all flex items-center gap-2">
          <RefreshCw className="w-4 h-4 text-cyan-400" /> Refresh Telemetry
        </button>
      </div>

      {/* Main Hardware Telemetry Grid Component */}
      <SystemStatus />

      {/* API Endpoint Diagnostic Specs */}
      <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-4 font-mono text-xs">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Server className="w-4 h-4 text-blue-400" /> API Server Diagnostic Specs
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
            <div className="flex items-center justify-between text-slate-400">
              <span className="font-semibold text-slate-200">FastAPI REST Server</span>
              <span className="text-emerald-400 font-bold">http://127.0.0.1:8000</span>
            </div>
            <div className="text-[11px] text-slate-500 space-y-1">
              <p>Active Routes: /api/v1/health, /api/v1/agent, /api/v1/tools</p>
              <p>WebSocket Stream: ws://127.0.0.1:8000/api/v1/agent/ws/session_id</p>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
            <div className="flex items-center justify-between text-slate-400">
              <span className="font-semibold text-slate-200">Ollama AI Endpoint</span>
              <span className="text-cyan-400 font-bold">http://localhost:11434</span>
            </div>
            <div className="text-[11px] text-slate-500 space-y-1">
              <p>Default Model: llama3.2</p>
              <p>Status: {systemMetrics.isBackendConnected ? 'Online & Listening' : 'Offline (Dev Mode)'}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
