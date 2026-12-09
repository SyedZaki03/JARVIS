import React from 'react';
import { useJarvis } from '../context/JarvisContext';
import { CheckCircle, Clock, AlertTriangle, PlayCircle, Layers } from 'lucide-react';

export const TaskProgress: React.FC = () => {
  const { activeTask } = useJarvis();

  if (!activeTask) {
    return (
      <div className="glass-panel p-4 rounded-2xl border border-slate-800/80 text-xs text-slate-500 font-mono text-center">
        No multi-step task active in queue.
      </div>
    );
  }

  const currentStepObj = activeTask.steps.find((s) => s.stepNumber === activeTask.currentStep);

  return (
    <div className="glass-panel p-4 rounded-2xl border border-slate-800/80 space-y-3">
      {/* Task Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800/80">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-cyan-400" />
          <h3 className="text-xs font-semibold font-mono text-slate-200 uppercase tracking-wider">
            Active Task Execution
          </h3>
        </div>
        <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/30 text-cyan-300">
          Step {activeTask.currentStep} of {activeTask.totalSteps}
        </span>
      </div>

      {/* Task Title & Current Action */}
      <div>
        <h4 className="text-xs font-semibold text-white tracking-wide">{activeTask.title}</h4>
        {currentStepObj && (
          <p className="text-[11px] text-cyan-400 font-mono mt-1 flex items-center gap-1.5">
            <PlayCircle className="w-3.5 h-3.5 text-cyan-400 animate-pulse shrink-0" />
            <span>Current Action: {currentStepObj.description}</span>
          </p>
        )}
      </div>

      {/* Stepper List */}
      <div className="space-y-1.5 pt-1">
        {activeTask.steps.map((step) => {
          const isDone = step.status === 'completed';
          const isInProgress = step.status === 'in_progress';
          const isFailed = step.status === 'failed';

          return (
            <div
              key={step.stepNumber}
              className={`p-2 rounded-xl border text-xs flex items-center justify-between transition-all ${
                isInProgress
                  ? 'bg-cyan-500/10 border-cyan-500/40 text-cyan-300'
                  : isDone
                  ? 'bg-slate-900/60 border-slate-800/80 text-slate-400'
                  : isFailed
                  ? 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                  : 'bg-slate-950/40 border-slate-800/40 text-slate-500'
              }`}
            >
              <div className="flex items-center gap-2">
                {isDone ? (
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                ) : isInProgress ? (
                  <Clock className="w-3.5 h-3.5 text-cyan-400 animate-spin shrink-0" />
                ) : isFailed ? (
                  <AlertTriangle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                ) : (
                  <div className="w-3.5 h-3.5 rounded-full border border-slate-700 shrink-0" />
                )}
                <span className="font-mono text-[11px]">
                  {isDone ? `✓ ${step.description}` : isInProgress ? `⏳ ${step.description}` : `Step ${step.stepNumber}: ${step.description}`}
                </span>
              </div>

              {step.toolName && (
                <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-950 text-slate-400 border border-slate-800">
                  {step.toolName}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
