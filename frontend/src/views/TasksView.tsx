import React, { useState } from 'react';
import { useJarvis } from '../context/JarvisContext';
import { CheckSquare, Plus, Trash2, CheckCircle2, Clock, Terminal } from 'lucide-react';

export const TasksView: React.FC = () => {
  const {
    activeTask,
    assistantTasks,
    createNewTask,
    updateTaskStatus,
    removeTask
  } = useJarvis();

  const [filterStatus, setFilterStatus] = useState<string>('ALL');
  const [newTitle, setNewTitle] = useState<string>('');
  const [newDesc, setNewDesc] = useState<string>('');
  const [newPriority, setNewPriority] = useState<string>('MEDIUM');
  const [newDueDate, setNewDueDate] = useState<string>('');

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    await createNewTask({
      title: newTitle.trim(),
      description: newDesc.trim(),
      priority: newPriority,
      due_date: newDueDate || undefined,
    });
    setNewTitle('');
    setNewDesc('');
    setNewDueDate('');
  };

  const filteredTasks = assistantTasks.filter((t) => {
    if (filterStatus === 'ALL') return true;
    return t.status === filterStatus;
  });

  return (
    <div className="flex-1 p-6 overflow-y-auto space-y-6">
      {/* Title Header */}
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <CheckSquare className="w-6 h-6 text-cyan-400" /> Personal Task & Reminders Manager
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Manage personal tasks, priorities, due dates, and monitor autonomous agent execution decomposition.
        </p>
      </div>

      {/* Task Creation Form & Task List */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Create New Task Form */}
        <form onSubmit={handleCreateTask} className="lg:col-span-4 glass-panel p-6 rounded-3xl border border-slate-800 space-y-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Plus className="w-4 h-4 text-cyan-400" /> Create New Task
          </h3>

          <div className="space-y-3 text-xs font-mono">
            <div>
              <label className="text-slate-400 block mb-1">Title *</label>
              <input
                type="text"
                placeholder="e.g. Work on ACINA backend"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 focus:border-cyan-500/50 text-slate-200 outline-none"
                required
              />
            </div>

            <div>
              <label className="text-slate-400 block mb-1">Description</label>
              <textarea
                placeholder="Details or step breakdown..."
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                rows={3}
                className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 focus:border-cyan-500/50 text-slate-200 outline-none font-sans"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-slate-400 block mb-1">Priority</label>
                <select
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 outline-none"
                >
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="URGENT">URGENT</option>
                </select>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Due Date</label>
                <input
                  type="text"
                  placeholder="e.g. 8 PM or 2026-09-10"
                  value={newDueDate}
                  onChange={(e) => setNewDueDate(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              className="w-full py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-extrabold transition-all shadow-[0_0_15px_rgba(6,182,212,0.25)] flex items-center justify-center gap-2 mt-2"
            >
              <Plus className="w-4 h-4 text-slate-950" /> Add Task
            </button>
          </div>
        </form>

        {/* Right Column: Task List Display with Filter */}
        <div className="lg:col-span-8 glass-panel p-6 rounded-3xl border border-slate-800 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <CheckSquare className="w-4 h-4 text-cyan-400" /> Tasks ({filteredTasks.length})
            </h3>
            <div className="flex items-center gap-1.5 text-xs font-mono">
              {['ALL', 'TODO', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'].map((st) => (
                <button
                  key={st}
                  onClick={() => setFilterStatus(st)}
                  className={`px-2.5 py-1 rounded-lg border transition-all text-[10px] uppercase font-bold ${
                    filterStatus === st
                      ? 'bg-cyan-500/20 border-cyan-500/50 text-cyan-300'
                      : 'bg-slate-900/60 border-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {st}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
            {filteredTasks.length > 0 ? (
              filteredTasks.map((task) => {
                const isCompleted = task.status === 'COMPLETED';

                return (
                  <div
                    key={task.id}
                    className={`p-4 rounded-2xl border flex items-center justify-between transition-all text-xs ${
                      isCompleted
                        ? 'bg-slate-950/40 border-slate-800/40 text-slate-500 line-through'
                        : 'bg-slate-900/80 border-slate-800 text-slate-200'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <button
                        onClick={() => updateTaskStatus(task.id, isCompleted ? 'TODO' : 'COMPLETED')}
                        className={`p-1 rounded-lg transition-all ${
                          isCompleted ? 'text-emerald-400' : 'text-slate-500 hover:text-emerald-400'
                        }`}
                      >
                        <CheckCircle2 className="w-5 h-5" />
                      </button>
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="font-bold text-sm text-slate-100">{task.title}</h4>
                          <span className={`text-[9px] font-mono px-2 py-0.5 rounded font-extrabold uppercase border ${
                            task.priority === 'URGENT' || task.priority === 'HIGH'
                              ? 'bg-rose-500/20 text-rose-400 border-rose-500/40'
                              : (task.priority === 'MEDIUM' ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' : 'bg-slate-800 text-slate-400 border-slate-700')
                          }`}>
                            {task.priority}
                          </span>
                        </div>
                        {task.description && (
                          <p className="text-xs text-slate-400 mt-1 font-sans">{task.description}</p>
                        )}
                        <div className="flex items-center gap-3 mt-2 text-[10px] font-mono text-slate-500">
                          {task.due_date && <span className="flex items-center gap-1"><Clock className="w-3 h-3 text-cyan-400" /> Due: {task.due_date}</span>}
                          <span>Status: {task.status}</span>
                        </div>
                      </div>
                    </div>

                    <button
                      onClick={() => removeTask(task.id)}
                      className="p-2 rounded-xl bg-slate-900 border border-slate-800 hover:border-rose-500/40 text-slate-400 hover:text-rose-400 transition-all shrink-0 ml-2"
                      title="Delete Task"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                );
              })
            ) : (
              <div className="text-center py-10 text-slate-500 text-xs font-mono">
                No tasks found in this view.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Active Multi-Step Agent Execution Task Details */}
      {activeTask && (
        <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div>
              <span className="text-[10px] font-mono text-cyan-400 uppercase tracking-widest block mb-1">
                Multi-Step Execution Task ID: {activeTask.id}
              </span>
              <h3 className="text-base font-bold text-white">{activeTask.title}</h3>
            </div>
            <span className="text-xs font-mono px-3 py-1 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 uppercase font-semibold">
              {activeTask.status}
            </span>
          </div>

          <div className="space-y-3 pt-2">
            {activeTask.steps.map((step) => {
              const isDone = step.status === 'completed';
              const isInProgress = step.status === 'in_progress';

              return (
                <div
                  key={step.stepNumber}
                  className={`p-4 rounded-2xl border text-xs flex items-center justify-between transition-all ${
                    isInProgress
                      ? 'bg-cyan-500/10 border-cyan-500/50 text-cyan-300 shadow-[0_0_15px_rgba(6,182,212,0.15)]'
                      : isDone
                      ? 'bg-slate-900/70 border-slate-800 text-slate-300'
                      : 'bg-slate-950/40 border-slate-800/40 text-slate-500'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={`w-7 h-7 rounded-xl flex items-center justify-center font-mono font-bold ${
                        isDone
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                          : isInProgress
                          ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/40'
                          : 'bg-slate-900 text-slate-600'
                      }`}
                    >
                      {step.stepNumber}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-200 block text-xs">{step.description}</span>
                      <span className="text-[10px] font-mono text-slate-500 uppercase">{step.status}</span>
                    </div>
                  </div>

                  {step.toolName && (
                    <div className="flex items-center gap-1.5 font-mono text-[11px] bg-slate-950 px-2.5 py-1 rounded-lg border border-slate-800 text-cyan-400">
                      <Terminal className="w-3.5 h-3.5" />
                      <span>{step.toolName}</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

