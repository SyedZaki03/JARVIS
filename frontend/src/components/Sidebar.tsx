import React from 'react';
import { useJarvis } from '../context/JarvisContext';
import { NavTab } from '../types/jarvis';
import {
  LayoutDashboard,
  MessageSquare,
  CheckSquare,
  Brain,
  FolderGit2,
  Sliders,
  HardDrive,
  Info,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';

const navItems: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'dashboard', label: 'Home', icon: LayoutDashboard },
  { id: 'conversations', label: 'Chat history', icon: MessageSquare },
  { id: 'tasks', label: 'Tasks', icon: CheckSquare },
  { id: 'memory', label: 'Memory', icon: Brain },
  { id: 'workspaces', label: 'Projects', icon: FolderGit2 },
  { id: 'system', label: 'System', icon: HardDrive },
  { id: 'settings', label: 'Settings', icon: Sliders },
  { id: 'about', label: 'About', icon: Info },
];

export const Sidebar: React.FC = () => {
  const { activeTab, setActiveTab, isSidebarCollapsed, setIsSidebarCollapsed } = useJarvis();

  return (
    <aside
      className={`border-r border-slate-800/80 glass-panel flex flex-col justify-between transition-all duration-300 z-20 ${
        isSidebarCollapsed ? 'w-16' : 'w-64'
      }`}
    >
      {/* Navigation Options List */}
      <div className="p-3 space-y-1.5">
        {!isSidebarCollapsed && (
          <div className="px-3 py-2 text-[10px] font-mono font-semibold tracking-wider text-slate-500 uppercase">
            Menu
          </div>
        )}

        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-medium transition-all ${
                isActive
                  ? 'bg-cyan-500/15 border border-cyan-500/40 text-cyan-300 shadow-[0_0_15px_rgba(6,182,212,0.15)] font-semibold'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60 border border-transparent'
              }`}
              title={item.label}
            >
              <div className="flex items-center gap-3">
                <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                {!isSidebarCollapsed && <span className="truncate">{item.label}</span>}
              </div>

            </button>
          );
        })}
      </div>

      {/* Collapse Toggle Footer */}
      <div className="p-3 border-t border-slate-800/80">
        <button
          onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
          className="w-full flex items-center justify-center gap-2 p-2 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-slate-700 text-slate-400 hover:text-white transition-all text-xs"
        >
          {isSidebarCollapsed ? (
            <ChevronRight className="w-4 h-4 text-cyan-400" />
          ) : (
            <>
              <ChevronLeft className="w-4 h-4 text-cyan-400" />
              <span className="font-mono text-[11px]">Hide menu</span>
            </>
          )}
        </button>
      </div>
    </aside>
  );
};
