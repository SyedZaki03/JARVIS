import React, { useState, useEffect } from 'react';
import { WorkspaceItem } from '../types/jarvis';
import { getWorkspaces, createWorkspace, selectWorkspace, startWorkspaceOrchestration } from '../services/api';
import { FolderGit2, Play, Plus, CheckCircle, Terminal, Layers, RefreshCw, AlertTriangle } from 'lucide-react';

export const WorkspacesPanel: React.FC = () => {
  const [workspaces, setWorkspaces] = useState<WorkspaceItem[]>([]);
  const [activeWs, setActiveWs] = useState<WorkspaceItem | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState<boolean>(false);
  const [startStatus, setStartStatus] = useState<string | null>(null);

  // Form modal state
  const [showAddModal, setShowAddModal] = useState<boolean>(false);
  const [newName, setNewName] = useState<string>('');
  const [newPath, setNewPath] = useState<string>('');
  const [newFrontendCmd, setNewFrontendCmd] = useState<string>('npm run dev');
  const [newBackendCmd, setNewBackendCmd] = useState<string>('python main.py');
  const [newDescription, setNewDescription] = useState<string>('');

  const fetchWorkspaceData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getWorkspaces();
      if (res.success) {
        setWorkspaces(res.workspaces);
        setActiveWs(res.active_workspace);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to fetch workspaces.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWorkspaceData();
  }, []);

  const handleSelectWorkspace = async (identifier: string) => {
    try {
      const res = await selectWorkspace(identifier);
      if (res.success) {
        setActiveWs(res.workspace);
        fetchWorkspaceData();
      }
    } catch (err: any) {
      alert(`Failed to set active workspace: ${err.message}`);
    }
  };

  const handleStartWorkspace = async (wsName: string) => {
    setIsStarting(true);
    setStartStatus(`Triggering 8-step startup sequence for workspace '${wsName}'...`);
    try {
      let res = await startWorkspaceOrchestration(wsName);
      if (res.requires_confirmation && res.permission_request) {
        const request = res.permission_request;
        const approved = window.confirm([
          `Start workspace ${request.name}?`,
          `Path: ${request.path}`,
          `Backend command: ${request.backend_command}`,
          `Frontend command: ${request.frontend_command}`,
          'These commands will run on this computer.',
        ].join('\n'));
        if (!approved) {
          setStartStatus('Workspace startup cancelled.');
          return;
        }
        res = await startWorkspaceOrchestration(wsName, request.approval_token);
      }
      if (res.success) {
        setStartStatus(`Workspace '${wsName}' launched successfully! Backend and Frontend processes active.`);
      } else {
        setStartStatus(`Startup notice: ${res.message}`);
      }
    } catch (err: any) {
      setStartStatus(`Error during multi-step execution: ${err.message}`);
    } finally {
      setIsStarting(false);
    }
  };

  const handleAddWorkspaceSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim() || !newPath.trim()) {
      alert('Workspace name and directory path are required.');
      return;
    }

    try {
      const res = await createWorkspace({
        name: newName.trim(),
        path: newPath.trim(),
        frontend_cmd: newFrontendCmd.trim(),
        backend_cmd: newBackendCmd.trim(),
        description: newDescription.trim()
      });

      if (res.success) {
        setShowAddModal(false);
        setNewName('');
        setNewPath('');
        fetchWorkspaceData();
      }
    } catch (err: any) {
      alert(`Failed to add workspace: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 glass-panel p-5 rounded-2xl border border-slate-800">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <FolderGit2 className="w-5 h-5 text-cyan-400" />
            Developer Workspaces
          </h2>
          <p className="text-xs text-slate-400 mt-1 font-sans">
            Configurable software project workspaces, background process controls, and multi-step dev execution.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchWorkspaceData}
            className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-white transition-colors"
            title="Refresh workspaces"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-3 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5 transition-all shadow-lg shadow-cyan-500/20"
          >
            <Plus className="w-4 h-4" /> New Workspace
          </button>
        </div>
      </div>

      {/* Active Workspace Banner */}
      {activeWs && (
        <div className="glass-panel p-5 rounded-2xl border border-cyan-500/40 bg-gradient-to-r from-cyan-950/20 via-slate-900/60 to-purple-950/20 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-xs font-mono font-bold text-cyan-300 uppercase tracking-wider">
                ACTIVE WORKSPACE: {activeWs.name}
              </span>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
              CONFIGURED & READY
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
            <div>
              <span className="text-slate-400 block text-[11px]">Workspace Path:</span>
              <code className="text-slate-200 bg-slate-950/60 px-2 py-1 rounded border border-slate-800 block truncate mt-0.5">
                {activeWs.path}
              </code>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <span className="text-slate-400 block text-[11px]">Frontend Launch:</span>
                <code className="text-cyan-400 bg-slate-950/60 px-2 py-1 rounded border border-slate-800 block truncate mt-0.5">
                  {activeWs.frontend_cmd}
                </code>
              </div>
              <div>
                <span className="text-slate-400 block text-[11px]">Backend Launch:</span>
                <code className="text-purple-400 bg-slate-950/60 px-2 py-1 rounded border border-slate-800 block truncate mt-0.5">
                  {activeWs.backend_cmd}
                </code>
              </div>
            </div>
          </div>

          {/* Action Bar */}
          <div className="flex items-center gap-3 pt-2">
            <button
              onClick={() => handleStartWorkspace(activeWs.name)}
              disabled={isStarting}
              className="px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs flex items-center gap-2 transition-all shadow-md shadow-cyan-500/20 disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              {isStarting ? 'Executing Startup...' : `Start ${activeWs.name}`}
            </button>
          </div>

          {startStatus && (
            <div className="p-3 rounded-xl bg-slate-950 border border-cyan-500/30 text-xs font-mono text-cyan-300 flex items-center gap-2">
              <Layers className="w-4 h-4 text-cyan-400 shrink-0" />
              <span>{startStatus}</span>
            </div>
          )}
        </div>
      )}

      {/* Workspaces List Grid */}
      <div className="space-y-3">
        <h3 className="text-xs font-semibold font-mono text-slate-400 uppercase tracking-wider">
          Configured Workspaces ({workspaces.length})
        </h3>

        {loading ? (
          <div className="glass-panel p-6 text-center text-xs font-mono text-slate-500">
            Loading workspaces...
          </div>
        ) : error ? (
          <div className="glass-panel p-4 rounded-xl border border-rose-500/30 text-xs text-rose-400 font-mono flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" /> {error}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {workspaces.map((ws) => (
              <div
                key={ws.id}
                className={`glass-panel p-4 rounded-2xl border transition-all ${
                  ws.is_active ? 'border-cyan-500/50 bg-slate-900/80' : 'border-slate-800/80 hover:border-slate-700 bg-slate-900/40'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <FolderGit2 className="w-4 h-4 text-cyan-400" />
                    {ws.name}
                  </h4>
                  {ws.is_active ? (
                    <span className="text-[9px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 flex items-center gap-1 font-bold">
                      <CheckCircle className="w-3 h-3 text-cyan-400" /> ACTIVE
                    </span>
                  ) : (
                    <button
                      onClick={() => handleSelectWorkspace(ws.id)}
                      className="text-[10px] font-mono px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
                    >
                      Set Active
                    </button>
                  )}
                </div>

                <p className="text-[11px] text-slate-400 line-clamp-1 mb-3">
                  {ws.description || 'Developer Workspace'}
                </p>

                <div className="space-y-1.5 text-[11px] font-mono">
                  <div className="text-slate-500 truncate">
                    <span className="text-slate-400 font-semibold">Path:</span> {ws.path}
                  </div>
                  <div className="text-slate-500 truncate">
                    <span className="text-slate-400 font-semibold">Frontend:</span> {ws.frontend_cmd}
                  </div>
                  <div className="text-slate-500 truncate">
                    <span className="text-slate-400 font-semibold">Backend:</span> {ws.backend_cmd}
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between">
                  <span className="text-[10px] font-mono text-slate-500">
                    Added: {new Date(ws.created_at).toLocaleDateString()}
                  </span>
                  <button
                    onClick={() => handleStartWorkspace(ws.name)}
                    className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-cyan-500 hover:text-slate-950 text-cyan-400 font-bold text-[11px] flex items-center gap-1.5 transition-all"
                  >
                    <Terminal className="w-3.5 h-3.5" /> Start Project
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add Workspace Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="glass-panel p-6 rounded-2xl border border-slate-700 max-w-lg w-full space-y-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
              Add Developer Workspace
            </h3>

            <form onSubmit={handleAddWorkspaceSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-300 font-mono mb-1">Workspace Name *</label>
                <input
                  type="text"
                  placeholder="e.g. ACINA"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-cyan-500"
                  required
                />
              </div>

              <div>
                <label className="block text-slate-300 font-mono mb-1">Directory Path *</label>
                <input
                  type="text"
                  placeholder="e.g. C:\Projects\ACINA"
                  value={newPath}
                  onChange={(e) => setNewPath(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-mono mb-1">Frontend Launch Command</label>
                  <input
                    type="text"
                    value={newFrontendCmd}
                    onChange={(e) => setNewFrontendCmd(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-mono mb-1">Backend Launch Command</label>
                  <input
                    type="text"
                    value={newBackendCmd}
                    onChange={(e) => setNewBackendCmd(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-mono mb-1">Description</label>
                <input
                  type="text"
                  placeholder="Optional project notes..."
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-xl p-2.5 text-slate-200 focus:outline-none focus:border-cyan-500"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700 font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold"
                >
                  Save Workspace
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
