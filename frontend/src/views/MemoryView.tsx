import React, { useState, useEffect, useCallback } from 'react';
import {
  Brain,
  Search,
  Plus,
  Trash2,
  Tag,
  Clock,
  Database,
  RefreshCw,
  CheckCircle2,
  Sparkles
} from 'lucide-react';
import { getMemories, addMemory, deleteMemory, clearMemories, MemoryItem } from '../services/api';
import { useJarvis } from '../context/JarvisContext';

export const MemoryView: React.FC = () => {
  const { addActivityLog } = useJarvis();
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  
  // Add Memory Form State
  const [isAddModalOpen, setIsAddModalOpen] = useState<boolean>(false);
  const [newContent, setNewContent] = useState<string>('');
  const [newCategory, setNewCategory] = useState<string>('fact');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  const fetchMemories = useCallback(async () => {
    setLoading(true);
    try {
      const catFilter = selectedCategory === 'all' ? undefined : selectedCategory;
      const res = await getMemories(catFilter, searchQuery || undefined);
      if (res.success && Array.isArray(res.memories)) {
        setMemories(res.memories);
      }
    } catch (err: any) {
      addActivityLog('warning', 'Failed to fetch persistent memories', err.message || String(err));
    } finally {
      setLoading(false);
    }
  }, [selectedCategory, searchQuery, addActivityLog]);

  useEffect(() => {
    fetchMemories();
  }, [fetchMemories]);

  const handleAddMemory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newContent.trim()) return;

    setIsSubmitting(true);
    try {
      const res = await addMemory(newContent.trim(), newCategory);
      if (res.success) {
        addActivityLog('success', `Memory created [${newCategory}]: "${newContent.trim()}"`);
        setNewContent('');
        setIsAddModalOpen(false);
        await fetchMemories();
      }
    } catch (err: any) {
      addActivityLog('error', 'Error adding memory', err.message || String(err));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteMemory = async (id: string, content: string) => {
    try {
      const res = await deleteMemory(id);
      if (res.success) {
        addActivityLog('info', `Deleted memory item: "${content.slice(0, 30)}..."`);
        setMemories((prev) => prev.filter((m) => m.id !== id));
      }
    } catch (err: any) {
      addActivityLog('error', 'Error deleting memory', err.message || String(err));
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm('Are you sure you want to clear ALL stored persistent memories? This cannot be undone.')) {
      return;
    }

    try {
      const res = await clearMemories();
      if (res.success) {
        addActivityLog('warning', `Cleared ${res.count} persistent memories.`);
        setMemories([]);
      }
    } catch (err: any) {
      addActivityLog('error', 'Error clearing memories', err.message || String(err));
    }
  };

  const getCategoryBadgeStyle = (cat: string) => {
    switch (cat.toLowerCase()) {
      case 'preference':
        return 'bg-purple-500/20 text-purple-300 border-purple-500/40';
      case 'fact':
        return 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40';
      case 'long_term':
        return 'bg-amber-500/20 text-amber-300 border-amber-500/40';
      case 'task':
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
      default:
        return 'bg-blue-500/20 text-blue-300 border-blue-500/40';
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-8">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 glass-panel p-6 rounded-2xl border border-slate-800">
        <div className="flex items-center gap-4">
          <div className="p-3.5 rounded-2xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 shadow-[0_0_20px_rgba(6,182,212,0.2)]">
            <Brain className="w-8 h-8 animate-pulse" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
              Persistent Memory Store
              <span className="text-xs font-mono px-2.5 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                MongoDB Active
              </span>
            </h1>
            <p className="text-xs text-slate-400 font-mono mt-0.5">
              Long-term user preferences, facts, and persistent workspace knowledge
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setIsAddModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-cyan-500 text-slate-950 font-bold text-xs hover:bg-cyan-400 transition-all shadow-[0_0_20px_rgba(6,182,212,0.3)]"
          >
            <Plus className="w-4 h-4" />
            Add Memory
          </button>
          <button
            onClick={fetchMemories}
            className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 hover:border-slate-700 text-slate-300 transition-all"
            title="Refresh Memory List"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          </button>
          {memories.length > 0 && (
            <button
              onClick={handleClearAll}
              className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 hover:bg-rose-500/20 transition-all"
              title="Clear All Memories"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 font-mono text-xs">
        <div className="glass-panel p-4 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">Total Memories</span>
          <span className="text-2xl font-bold text-cyan-400">{memories.length}</span>
        </div>
        <div className="glass-panel p-4 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">User Preferences</span>
          <span className="text-2xl font-bold text-purple-400">
            {memories.filter((m) => m.category === 'preference').length}
          </span>
        </div>
        <div className="glass-panel p-4 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">Important Facts</span>
          <span className="text-2xl font-bold text-emerald-400">
            {memories.filter((m) => m.category === 'fact').length}
          </span>
        </div>
        <div className="glass-panel p-4 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">Persistence Engine</span>
          <span className="text-sm font-bold text-white flex items-center gap-1.5 mt-1">
            <Database className="w-4 h-4 text-cyan-400" />
            Mongo / JSON
          </span>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 glass-panel p-4 rounded-xl border border-slate-800">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search memories by keyword or phrase..."
            className="w-full pl-10 pr-4 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 text-xs focus:outline-none focus:border-cyan-500/50"
          />
        </div>

        <div className="flex items-center gap-2 overflow-x-auto pb-1 sm:pb-0 text-xs font-mono">
          {['all', 'preference', 'fact', 'long_term', 'task'].map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg border transition-all uppercase font-semibold whitespace-nowrap ${
                selectedCategory === cat
                  ? 'bg-cyan-500/20 text-cyan-300 border-cyan-500/50 shadow-[0_0_10px_rgba(6,182,212,0.2)]'
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Memory List Grid */}
      {loading ? (
        <div className="glass-panel p-12 rounded-2xl border border-slate-800 text-center font-mono text-slate-400 text-xs">
          <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-cyan-400" />
          Loading persistent memories...
        </div>
      ) : memories.length === 0 ? (
        <div className="glass-panel p-12 rounded-2xl border border-slate-800 text-center font-mono text-slate-400 text-xs">
          <Brain className="w-10 h-10 mx-auto mb-3 text-slate-600" />
          <p className="text-slate-300 font-bold mb-1">No Memories Found</p>
          <p className="text-slate-500">
            Tell JARVIS "Remember that I prefer dark themes" or click "Add Memory" above.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {memories.map((item) => (
            <div
              key={item.id}
              className="glass-panel p-5 rounded-xl border border-slate-800 hover:border-slate-700 transition-all flex flex-col justify-between group relative"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span
                    className={`text-[10px] font-mono font-bold px-2.5 py-0.5 rounded-full border uppercase ${getCategoryBadgeStyle(
                      item.category
                    )}`}
                  >
                    {item.category}
                  </span>
                  <div className="flex items-center gap-2 text-[11px] font-mono text-slate-500">
                    <Clock className="w-3.5 h-3.5" />
                    {item.created_at ? item.created_at.slice(0, 10) : 'Recent'}
                  </div>
                </div>

                <p className="text-sm text-slate-200 font-sans leading-relaxed mb-4">
                  "{item.content}"
                </p>
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-slate-800/80 text-[11px] font-mono text-slate-400">
                <span className="flex items-center gap-1.5">
                  <Tag className="w-3.5 h-3.5 text-cyan-400" />
                  Source: <span className="text-slate-300">{item.source || 'user_prompt'}</span>
                </span>

                <button
                  onClick={() => handleDeleteMemory(item.id, item.content)}
                  className="p-1.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 transition-all"
                  title="Delete memory"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Memory Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="glass-panel p-6 rounded-2xl border border-slate-800 w-full max-w-lg space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-white text-base flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-cyan-400" />
                Add Persistent Memory
              </h3>
              <button
                onClick={() => setIsAddModalOpen(false)}
                className="text-slate-400 hover:text-white font-mono text-sm"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleAddMemory} className="space-y-4 text-xs font-mono">
              <div>
                <label className="block text-slate-400 mb-1.5">Category</label>
                <select
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 focus:outline-none focus:border-cyan-500/50"
                >
                  <option value="fact">Fact (Knowledge / Project Details)</option>
                  <option value="preference">Preference (UI / Workstyle)</option>
                  <option value="long_term">Long Term Goal / Directives</option>
                  <option value="task">Task Note</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1.5">Memory Content</label>
                <textarea
                  value={newContent}
                  onChange={(e) => setNewContent(e.target.value)}
                  rows={4}
                  placeholder="e.g. User prefers dark themes and works on ACINA project."
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 focus:outline-none focus:border-cyan-500/50"
                  required
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsAddModalOpen(false)}
                  className="px-4 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 font-bold hover:bg-cyan-400 transition-all flex items-center gap-2"
                >
                  {isSubmitting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                  Save Memory
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
