import React, { useState } from 'react';
import { useJarvis } from '../context/JarvisContext';
import { MessageSquare, Search, Trash2, Bot, User, ArrowRight } from 'lucide-react';

export const ConversationsView: React.FC = () => {
  const { messages, sendMessage, clearMessages } = useJarvis();
  const [searchTerm, setSearchTerm] = useState<string>('');

  const filteredMessages = messages.filter((m) =>
    m.text.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="flex-1 p-6 overflow-y-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <MessageSquare className="w-6 h-6 text-cyan-400" /> Conversations Archive
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Search conversation context history and ReAct agent interaction threads.
          </p>
        </div>

        <button
          onClick={clearMessages}
          className="px-4 py-2 rounded-xl bg-slate-900 border border-slate-800 hover:border-rose-500/40 text-slate-300 hover:text-rose-400 text-xs font-mono transition-all flex items-center gap-2"
        >
          <Trash2 className="w-4 h-4 text-rose-400" /> Clear Thread History
        </button>
      </div>

      {/* Search Input */}
      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Filter conversation messages..."
          className="w-full bg-slate-900/80 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/50"
        />
      </div>

      {/* Messages List */}
      <div className="space-y-3">
        {filteredMessages.length === 0 ? (
          <div className="glass-panel p-8 rounded-2xl text-center text-slate-500 text-xs font-mono">
            No matching messages found in active context session.
          </div>
        ) : (
          filteredMessages.map((msg) => {
            const isUser = msg.sender === 'user';
            return (
              <div
                key={msg.id}
                className={`glass-panel p-4 rounded-2xl border border-slate-800/80 flex items-start gap-3 ${
                  isUser ? 'border-l-4 border-l-blue-500' : 'border-l-4 border-l-cyan-500'
                }`}
              >
                <div
                  className={`p-2 rounded-lg text-xs font-bold shrink-0 ${
                    isUser ? 'bg-blue-600 text-white' : 'bg-cyan-500/20 text-cyan-400'
                  }`}
                >
                  {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>

                <div className="flex-1">
                  <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 mb-1">
                    <span className="font-semibold text-slate-200">{msg.sender.toUpperCase()}</span>
                    <span>{msg.timestamp}</span>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed font-sans">{msg.text}</p>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Quick Test Prompt Trigger */}
      <div className="pt-4 border-t border-slate-800">
        <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2 font-mono">
          Sample Conversation Starters
        </h3>
        <div className="flex flex-wrap gap-2 text-xs font-mono">
          {[
            'Explain JARVIS architecture layer design.',
            'What tool permission levels exist?',
            'Check Ollama LLM endpoint health status.',
          ].map((promptText, i) => (
            <button
              key={i}
              onClick={() => sendMessage(promptText)}
              className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-300 transition-all flex items-center gap-1.5"
            >
              <span>"{promptText}"</span>
              <ArrowRight className="w-3.5 h-3.5 text-cyan-400" />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
