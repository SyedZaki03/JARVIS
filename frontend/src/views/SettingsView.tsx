import React, { useState } from 'react';
import { Sliders, Cpu, Shield, Save, Check } from 'lucide-react';

export const SettingsView: React.FC = () => {
  const [ollamaUrl, setOllamaUrl] = useState<string>('http://localhost:11434');
  const [defaultModel, setDefaultModel] = useState<string>('llama3.2');
  const [permissionMode, setPermissionMode] = useState<string>('strict');
  const [savedNotice, setSavedNotice] = useState<boolean>(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedNotice(true);
    setTimeout(() => setSavedNotice(false), 3000);
  };

  return (
    <div className="flex-1 p-6 overflow-y-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Sliders className="w-6 h-6 text-cyan-400" /> Configuration & Settings
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Customize Ollama model servers, permission security modes, and voice engine choices.
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-6 max-w-3xl">
        {/* LLM Settings */}
        <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 font-mono">
            <Cpu className="w-4 h-4 text-cyan-400" /> LLM Provider Settings (Ollama)
          </h3>

          <div className="space-y-4 text-xs font-sans">
            <div>
              <label className="block text-slate-300 font-medium mb-1.5 font-mono">Ollama Base URL</label>
              <input
                type="text"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-500/50 font-mono"
              />
            </div>

            <div>
              <label className="block text-slate-300 font-medium mb-1.5 font-mono">Default Target Model</label>
              <select
                value={defaultModel}
                onChange={(e) => setDefaultModel(e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-500/50 font-mono"
              >
                <option value="llama3.2">llama3.2 (Recommended Default)</option>
                <option value="qwen2.5">qwen2.5 (High Performance Coding)</option>
                <option value="mistral">mistral (General Reasoning)</option>
              </select>
            </div>
          </div>
        </div>

        {/* Security Policy Settings */}
        <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 font-mono">
            <Shield className="w-4 h-4 text-amber-400" /> Security & Permission Policy
          </h3>

          <div className="space-y-3 text-xs">
            <label className="flex items-center gap-3 p-3 rounded-xl bg-slate-900 border border-slate-800 cursor-pointer">
              <input
                type="radio"
                name="perm"
                value="strict"
                checked={permissionMode === 'strict'}
                onChange={(e) => setPermissionMode(e.target.value)}
                className="accent-cyan-500"
              />
              <div>
                <span className="font-bold text-white font-mono block">STRICT MODE (Recommended)</span>
                <span className="text-[11px] text-slate-400">
                  Require explicit UI confirmation for all file modifications, application launches, and system commands.
                </span>
              </div>
            </label>

            <label className="flex items-center gap-3 p-3 rounded-xl bg-slate-900 border border-slate-800 cursor-pointer">
              <input
                type="radio"
                name="perm"
                value="standard"
                checked={permissionMode === 'standard'}
                onChange={(e) => setPermissionMode(e.target.value)}
                className="accent-cyan-500"
              />
              <div>
                <span className="font-bold text-white font-mono block">STANDARD MODE</span>
                <span className="text-[11px] text-slate-400">
                  Auto-confirm trusted file reads; prompt for executable system tools.
                </span>
              </div>
            </label>
          </div>
        </div>

        {/* Save Button */}
        <div className="flex items-center gap-4">
          <button
            type="submit"
            className="py-3 px-6 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs transition-all flex items-center gap-2 shadow-[0_0_20px_rgba(6,182,212,0.25)]"
          >
            <Save className="w-4 h-4" /> Save Configuration
          </button>

          {savedNotice && (
            <span className="text-xs font-mono text-emerald-400 flex items-center gap-1.5">
              <Check className="w-4 h-4" /> Settings updated successfully!
            </span>
          )}
        </div>
      </form>
    </div>
  );
};
