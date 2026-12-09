import React, { useState } from 'react';
import { useJarvis } from '../context/JarvisContext';
import { VoiceButton } from './VoiceButton';
import { Send, Sparkles, Trash2 } from 'lucide-react';

export const CommandInput: React.FC = () => {
  const { jarvisState, sendMessage, toggleVoiceListening, clearMessages } = useJarvis();
  const [text, setText] = useState<string>('');

  const isBusy = jarvisState === 'thinking' || jarvisState === 'executing';

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() || isBusy) return;
    sendMessage(text);
    setText('');
  };

  return (
    <form onSubmit={handleSubmit} className="flex items-end gap-2 sm:gap-3">
      {/* Microphone Voice Button */}
      <VoiceButton
        isListening={jarvisState === 'listening'}
        onToggle={toggleVoiceListening}
      />

      {/* Text Command Field */}
      <div className="relative flex-1">
        <textarea
          rows={1}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            e.currentTarget.style.height = 'auto';
            e.currentTarget.style.height = `${Math.min(e.currentTarget.scrollHeight, 128)}px`;
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }}
          disabled={isBusy}
          placeholder={
            isBusy
              ? 'JARVIS is working…'
              : 'Message JARVIS…'
          }
          aria-label="Message JARVIS"
          className="w-full min-h-12 max-h-32 resize-none overflow-y-auto bg-slate-950/80 border border-slate-800 rounded-xl px-4 py-3 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-400/50 focus:ring-1 focus:ring-amber-400/30 transition-all font-sans disabled:opacity-50"
        />
        {text && (
          <button
            type="button"
            onClick={() => setText('')}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 text-xs"
          >
            Clear
          </button>
        )}
      </div>

      {/* Clear Chat Button */}
      <button
        type="button"
        onClick={clearMessages}
        className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-rose-400 hover:border-rose-500/30 transition-all hidden sm:flex"
        title="Clear conversation"
        aria-label="Clear conversation"
      >
        <Trash2 className="w-5 h-5" />
      </button>

      {/* Send Button */}
      <button
        type="submit"
        disabled={!text.trim() || isBusy}
        className="py-3 px-5 rounded-xl bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 text-slate-950 font-bold text-xs sm:text-sm transition-all flex items-center gap-2 shadow-[0_0_20px_rgba(6,182,212,0.25)] shrink-0"
      >
        <span className="hidden sm:inline">Send</span>
        {isBusy ? <Sparkles className="w-4 h-4 animate-spin text-slate-950" /> : <Send className="w-4 h-4" />}
      </button>
    </form>
  );
};
