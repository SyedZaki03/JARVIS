import React from 'react';
import { useJarvis } from '../context/JarvisContext';
import { Terminal, Shield, AlertTriangle, CheckCircle2, Info } from 'lucide-react';

export const ActivityLog: React.FC = () => {
  const { activityLogs } = useJarvis();

  const getLogIcon = (type: string) => {
    switch (type) {
      case 'tool':
        return <Terminal className="w-3.5 h-3.5 text-cyan-400 shrink-0" />;
      case 'success':
        return <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />;
      case 'warning':
        return <Shield className="w-3.5 h-3.5 text-amber-400 shrink-0" />;
      case 'error':
        return <AlertTriangle className="w-3.5 h-3.5 text-rose-400 shrink-0" />;
      default:
        return <Info className="w-3.5 h-3.5 text-blue-400 shrink-0" />;
    }
  };

  return (
    <div className="glass-panel p-4 rounded-2xl border border-slate-800/80 space-y-3 flex-1 flex flex-col min-h-[220px]">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800/80">
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-cyan-400" />
          <h3 className="text-xs font-semibold font-mono text-slate-200 uppercase tracking-wider">
            Activity & Security Console
          </h3>
        </div>
        <span className="text-[10px] font-mono text-slate-500">
          {activityLogs.length} Events Logged
        </span>
      </div>

      {/* Log Feed */}
      <div className="flex-1 overflow-y-auto space-y-2 pr-1 font-mono text-[11px]">
        {activityLogs.length === 0 ? (
          <p className="text-slate-500 text-center py-4">No recent activity logs.</p>
        ) : (
          activityLogs.map((log) => (
            <div
              key={log.id}
              className="p-2 rounded-xl bg-slate-900/50 border border-slate-800/60 flex items-start gap-2.5 hover:border-slate-700 transition-colors"
            >
              <div className="mt-0.5">{getLogIcon(log.type)}</div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2 text-slate-400 text-[10px]">
                  <span className="text-slate-300 font-semibold truncate">{log.message}</span>
                  <span className="text-slate-500 shrink-0">{log.timestamp}</span>
                </div>
                {log.details && (
                  <p className="text-[10px] text-slate-500 mt-1 bg-slate-950 p-1.5 rounded border border-slate-800/80 font-mono whitespace-pre-wrap">
                    {log.details}
                  </p>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
