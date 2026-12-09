import React from 'react';
import { JarvisProvider, useJarvis } from './context/JarvisContext';
import { TopBar } from './components/TopBar';
import { Sidebar } from './components/Sidebar';
import { DashboardView } from './views/DashboardView';
import { ConversationsView } from './views/ConversationsView';
import { TasksView } from './views/TasksView';
import { MemoryView } from './views/MemoryView';
import { WorkspacesView } from './views/WorkspacesView';
import { SystemView } from './views/SystemView';
import { SettingsView } from './views/SettingsView';
import { AboutView } from './views/AboutView';
import { Shield } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const MainLayout: React.FC = () => {
  const { activeTab, pendingPermission, handlePermissionResponse } = useJarvis();

  const renderActiveView = () => {
    switch (activeTab) {
      case 'dashboard':
        return <DashboardView />;
      case 'conversations':
        return <ConversationsView />;
      case 'tasks':
        return <TasksView />;
      case 'memory':
        return <MemoryView />;
      case 'workspaces':
        return <WorkspacesView />;
      case 'system':
        return <SystemView />;
      case 'settings':
        return <SettingsView />;
      case 'about':
        return <AboutView />;
      default:
        return <DashboardView />;
    }
  };

  return (
    <div className="h-screen bg-[#070707] text-slate-100 flex flex-col font-sans overflow-hidden jarvis-grid-bg selection:bg-amber-400 selection:text-slate-950">
      {/* Fixed Top Navigation Bar */}
      <TopBar />

      {/* Main Container */}
      <div className="flex-1 flex overflow-hidden">
        {/* Navigation Sidebar */}
        <Sidebar />

        {/* Dynamic View Viewport */}
        <main className="flex-1 flex flex-col bg-black/30 backdrop-blur-[2px] relative overflow-hidden">
          {renderActiveView()}
        </main>
      </div>

      {/* Real Interactive Security Permission Confirmation Modal */}
      <AnimatePresence>
        {pendingPermission && (() => {
          const isDangerous = pendingPermission.permissionLevel === 'DANGEROUS';
          const riskLevel = isDangerous ? 'HIGH' : (pendingPermission.permissionLevel === 'CONFIRM_REQUIRED' ? 'MEDIUM' : 'LOW');
          const targetStr = pendingPermission.arguments.file_path ||
                            pendingPermission.arguments.folder_path ||
                            pendingPermission.arguments.command ||
                            pendingPermission.arguments.source_path ||
                            pendingPermission.arguments.query ||
                            JSON.stringify(pendingPermission.arguments);
          const actionDisplay = pendingPermission.toolName
            .replace(/_/g, ' ')
            .replace(/\b\w/g, (c) => c.toUpperCase());

          return (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-slate-950/85 backdrop-blur-md z-50 flex items-center justify-center p-4"
            >
              <motion.div
                initial={{ scale: 0.95, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.95, opacity: 0 }}
                className={`bg-slate-900 border ${
                  isDangerous ? 'border-rose-500/60 shadow-rose-500/20' : 'border-amber-500/40 shadow-amber-500/10'
                } rounded-3xl p-6 max-w-md w-full shadow-2xl space-y-5`}
              >
                <div className="flex items-start gap-4">
                  <div className={`p-3 rounded-2xl ${
                    isDangerous ? 'bg-rose-500/10 border border-rose-500/30 text-rose-400' : 'bg-amber-500/10 border border-amber-500/30 text-amber-400'
                  } shrink-0`}>
                    <Shield className="w-7 h-7" />
                  </div>
                  <div>
                    <h3 className="font-bold text-base text-white">Security Confirmation Required</h3>
                    <p className="text-xs text-slate-400 mt-1">
                      JARVIS will not execute this operation before user approval.
                    </p>
                  </div>
                </div>

                <div className="glass-panel p-4 rounded-2xl space-y-3 font-mono border-slate-800 text-xs">
                  <div className="flex justify-between items-center border-b border-slate-800/80 pb-2">
                    <span className="text-slate-400 font-sans uppercase text-[11px] font-semibold">Action:</span>
                    <span className="text-cyan-400 font-bold tracking-wide">{actionDisplay}</span>
                  </div>

                  <div className="flex justify-between items-start border-b border-slate-800/80 pb-2">
                    <span className="text-slate-400 font-sans uppercase text-[11px] font-semibold">Target:</span>
                    <span className="text-slate-200 font-bold text-right truncate max-w-[200px]">{targetStr}</span>
                  </div>

                  <div className="flex justify-between items-center">
                    <span className="text-slate-400 font-sans uppercase text-[11px] font-semibold">Risk:</span>
                    <span className={`px-2.5 py-0.5 rounded font-extrabold text-[11px] border ${
                      riskLevel === 'HIGH'
                        ? 'bg-rose-500/20 text-rose-400 border-rose-500/40 shadow-[0_0_10px_rgba(244,63,94,0.3)]'
                        : (riskLevel === 'MEDIUM' ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' : 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40')
                    }`}>
                      {riskLevel}
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-end gap-3 pt-2">
                  <button
                    onClick={() => handlePermissionResponse(false)}
                    className="px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold text-xs transition-all"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={() => handlePermissionResponse(true)}
                    className={`px-6 py-2.5 rounded-xl ${
                      isDangerous
                        ? 'bg-rose-600 hover:bg-rose-500 text-white shadow-[0_0_20px_rgba(225,29,72,0.35)]'
                        : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-[0_0_20px_rgba(16,185,129,0.25)]'
                    } font-extrabold text-xs transition-all`}
                  >
                    Confirm
                  </button>
                </div>
              </motion.div>
            </motion.div>
          );
        })()}
      </AnimatePresence>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <JarvisProvider>
      <MainLayout />
    </JarvisProvider>
  );
};

export default App;
