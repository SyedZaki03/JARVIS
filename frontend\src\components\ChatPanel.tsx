import React, { useRef, useEffect, useState } from 'react';
import { useJarvis } from '../context/JarvisContext';
import { Bot, User, Terminal, Sparkles, MessageSquare, StopCircle, CheckCircle2, Circle, Clock3, AlertTriangle, LoaderCircle } from 'lucide-react';
import { motion } from 'framer-motion';

export const ChatPanel: React.FC = () => {
  const { messages, jarvisState, sendMessage, cancelCurrentRequest, activeTask, currentActionProgress } = useJarvis();
  const feedRef = useRef<HTMLDivElement>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const isBusy = jarvisState === 'thinking' || jarvisState === 'executing';

  useEffect(() => {
    if (!isBusy) {
      setElapsedSeconds(0);
      return;
    }
    const startedAt = Date.now();
    const updateElapsed = () => setElapsedSeconds(Math.floor((Date.now() - startedAt) / 1000));
    updateElapsed();
    const timer = window.setInterval(updateElapsed, 1000);
    return () => window.clearInterval(timer);
  }, [isBusy]);

  useEffect(() => {
    const feed = feedRef.current;
    if (feed) feed.scrollTo({ top: feed.scrollHeight, behavior: 'smooth' });
  }, [messages, jarvisState]);

  return (
    <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-800/80 flex items-center justify-between bg-slate-900/30">
        <div className="flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-amber-300" />
          <h2 className="text-sm font-medium text-slate-200">Conversation</h2>
        </div>
        {messages.length > 0 && <span className="text-xs text-slate-500">{messages.length} messages</span>}
      </div>

      {/* Messages Feed */}
      <div ref={feedRef} className="flex-1 min-h-0 p-4 overflow-y-auto space-y-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-6 text-slate-500">
            <Bot className="w-10 h-10 mb-3 opacity-50 text-amber-300" />
            <p className="text-sm font-medium text-slate-300">Your conversation starts here</p>
            <p className="text-xs text-slate-500 mt-1 max-w-sm">
              Ask a question, request help with code, or tell JARVIS what you need done.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              {['What can you help me with?', 'Check my system status', 'Write a Python function'].map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => sendMessage(prompt)}
                  className="rounded-full border border-slate-700 bg-slate-900/70 px-3 py-2 text-xs text-slate-300 hover:border-amber-400/50 hover:text-amber-100 transition-colors"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => {
            const isUser = msg.sender === 'user';
            const isJarvis = msg.sender === 'jarvis';
            return (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-3 max-w-2xl ${isUser ? 'ml-auto flex-row-reverse' : ''}`}
              >
                <div
                  className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs shrink-0 font-bold ${
                    isUser
                      ? 'bg-blue-600 text-white shadow-[0_0_10px_rgba(37,99,235,0.3)]'
                      : isJarvis
                      ? 'bg-cyan-500/20 border border-cyan-500/40 text-cyan-400 shadow-[0_0_10px_rgba(6,182,212,0.2)]'
                      : 'bg-amber-500/20 border border-amber-500/40 text-amber-400'
                  }`}
                >
                  {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>

                <div
                  className={`p-3.5 rounded-2xl text-xs leading-relaxed ${
                    isUser
                      ? 'bg-blue-600 text-white rounded-tr-none'
                      : isJarvis
                      ? 'glass-panel text-slate-200 rounded-tl-none border-slate-800/80 shadow-md'
                      : 'bg-amber-500/10 border border-amber-500/20 text-amber-200 rounded-tl-none font-mono'
                  }`}
                >
                  <div className="flex items-center justify-between gap-4 mb-1 text-[10px] opacity-70 font-mono">
                    <span className="font-semibold">{msg.sender.toUpperCase()}</span>
                    <span className="flex items-center gap-2">
                      {msg.model && <span className="text-amber-300/80">LOCAL · {msg.model}</span>}
                      <span>{msg.timestamp}</span>
                    </span>
                  </div>

                  {msg.timeline && msg.timeline.length > 0 && (
                    <ol className={`${msg.text ? 'mb-3' : ''} space-y-2 border-l border-slate-700/80 pl-3`} aria-label="Action timeline">
                      {msg.timeline.map((entry) => {
                        const StatusIcon = entry.stage === 'success'
                          ? CheckCircle2
                          : entry.stage === 'waiting'
                          ? Clock3
                          : entry.stage === 'error'
                          ? AlertTriangle
                          : entry.stage === 'cancelled'
                          ? StopCircle
                          : entry.stage === 'running'
                          ? LoaderCircle
                          : Circle;
                        const tone = entry.stage === 'success'
                          ? 'text-emerald-300'
                          : entry.stage === 'waiting'
                          ? 'text-amber-300'
                          : entry.stage === 'error'
                          ? 'text-rose-300'
                          : entry.stage === 'cancelled'
                          ? 'text-slate-400'
                          : entry.stage === 'running'
                          ? 'text-cyan-300'
                          : 'text-slate-400';
                        return (
                          <li key={entry.id} className="flex items-start gap-2 text-xs">
                            <StatusIcon className={`mt-0.5 h-3.5 w-3.5 shrink-0 ${tone} ${entry.stage === 'running' ? 'animate-spin' : ''}`} />
                            <span className="min-w-0 flex-1 text-slate-300">{entry.message}</span>
                            <time className="shrink-0 text-[10px] text-slate-500">{entry.timestamp}</time>
                          </li>
                        );
                      })}
                    </ol>
                  )}

                  {msg.text && <p className="whitespace-pre-wrap">{msg.text}</p>}

                  {msg.toolCall && (
                    <div className="mt-2 pt-2 border-t border-slate-700/50 font-mono text-[11px] flex items-center gap-2 text-cyan-300">
                      <Terminal className="w-3.5 h-3.5 text-cyan-400" />
                      <span>Tool Execution: <code className="bg-slate-900 px-1 py-0.5 rounded text-cyan-400">{msg.toolCall.name}</code></span>
                    </div>
                  )}
                </div>
              </motion.div>
            );
          })
        )}

        {isBusy && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            role="status"
            aria-live="polite"
            className="flex items-center gap-3 rounded-xl border border-amber-400/20 bg-amber-400/5 p-3 text-sm text-slate-200"
          >
            <Sparkles className="w-4 h-4 shrink-0 animate-spin text-amber-300" />
            <div className="min-w-0 flex-1">
              <span className="block font-medium">{currentActionProgress?.message || (jarvisState === 'executing' && activeTask
                ? activeTask.title
                : elapsedSeconds >= 8 ? 'Waiting for the local model…' : 'Working on your request…')}</span>
              <span className="text-xs text-slate-400">
                {jarvisState === 'executing' && activeTask
                  ? `Step ${activeTask.currentStep} of ${activeTask.totalSteps}`
                  : `${Math.floor(elapsedSeconds / 60)}:${String(elapsedSeconds % 60).padStart(2, '0')} elapsed · You can stop this request`}
              </span>
            </div>
            <button
              type="button"
              onClick={cancelCurrentRequest}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-rose-400/30 px-3 py-2 text-xs font-medium text-rose-200 hover:border-rose-300/60 hover:bg-rose-400/10 transition-colors"
            >
              <StopCircle className="w-4 h-4" /> Stop
            </button>
          </motion.div>
        )}

      </div>
    </div>
  );
};
