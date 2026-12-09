import React, { createContext, useContext, useState, useEffect, useRef, useCallback, ReactNode } from 'react';
import {
  JarvisState,
  NavTab,
  ChatMessage,
  ActionTimelineEntry,
  ActivityLogItem,
  ActiveTask,
  SystemMetrics
} from '../types/jarvis';
import {
  streamChatMessage,
  transcribeAudio,
  synthesizeSpeech,
  getWakeWordStatus,
  toggleWakeWord,
  getSystemTelemetry,
  getActiveTaskApi,
  emergencyStopApi,
  setKillSwitchApi,
  getKillSwitchApi,
  getAssistantTasksApi,
  createAssistantTaskApi,
  updateAssistantTaskStatusApi,
  deleteAssistantTaskApi,
  getAssistantRemindersApi,
  dismissAssistantReminderApi,
  getAssistantNotesApi,
  getDailyBriefingApi,
  AssistantTask,
  AssistantReminder,
  AssistantNote,
  ApiError
} from '../services/api';

export interface PendingPermission {
  sessionId: string;
  toolName: string;
  permissionLevel: 'SAFE' | 'CONFIRM_REQUIRED' | 'DANGEROUS';
  description: string;
  arguments: Record<string, any>;
  originalPrompt: string;
  approvalToken: string;
}

interface JarvisContextType {
  jarvisState: JarvisState;
  setJarvisState: (state: JarvisState) => void;
  activeTab: NavTab;
  setActiveTab: (tab: NavTab) => void;
  isSidebarCollapsed: boolean;
  setIsSidebarCollapsed: (collapsed: boolean) => void;
  messages: ChatMessage[];
  activityLogs: ActivityLogItem[];
  activeTask: ActiveTask | null;
  currentActionProgress: ActionTimelineEntry | null;
  systemMetrics: SystemMetrics;
  pendingPermission: PendingPermission | null;
  isWakeWordListening: boolean;
  isKillSwitchActive: boolean;
  assistantTasks: AssistantTask[];
  assistantReminders: AssistantReminder[];
  assistantNotes: AssistantNote[];
  dailyBriefing: any | null;
  refreshAssistantData: () => Promise<void>;
  createNewTask: (data: { title: string; description?: string; priority?: string; due_date?: string }) => Promise<void>;
  updateTaskStatus: (id: string, status: string) => Promise<void>;
  removeTask: (id: string) => Promise<void>;
  dismissReminder: (id: string) => Promise<void>;
  enableDesktopAlerts: () => Promise<boolean>;
  sendMessage: (text: string, userConfirmed?: boolean) => Promise<void>;
  cancelCurrentRequest: () => void;
  handlePermissionResponse: (approved: boolean) => Promise<void>;
  toggleVoiceListening: () => Promise<void>;
  toggleWakeWordListening: (enable?: boolean) => Promise<void>;
  toggleKillSwitch: () => Promise<void>;
  triggerEmergencyStop: () => Promise<void>;
  clearMessages: () => void;
  addActivityLog: (type: ActivityLogItem['type'], message: string, details?: string) => void;
}

const defaultSystemMetrics: SystemMetrics = {
  cpuUsage: 0,
  ramUsageGB: 0,
  ramTotalGB: 0,
  gpuUsage: 0,
  gpuName: 'Telemetry unavailable',
  storageUsedGB: 0,
  storageTotalGB: 0,
  networkKbps: 0,
  uptimeHours: 0,
  isBackendConnected: false,
};

const JarvisContext = createContext<JarvisContextType | undefined>(undefined);

export const JarvisProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [jarvisState, setJarvisState] = useState<JarvisState>('idle');
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(false);
  const [pendingPermission, setPendingPermission] = useState<PendingPermission | null>(null);
  const [isWakeWordListening, setIsWakeWordListening] = useState<boolean>(false);
  const [isKillSwitchActive, setIsKillSwitchActive] = useState<boolean>(false);

  const [assistantTasks, setAssistantTasks] = useState<AssistantTask[]>([]);
  const [assistantReminders, setAssistantReminders] = useState<AssistantReminder[]>([]);
  const [assistantNotes, setAssistantNotes] = useState<AssistantNote[]>([]);
  const [dailyBriefing, setDailyBriefing] = useState<any | null>(null);
  const notifiedReminderIds = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (typeof Notification === 'undefined' || Notification.permission !== 'granted') return;
    for (const reminder of assistantReminders) {
      if (reminder.status !== 'TRIGGERED' || notifiedReminderIds.current.has(reminder.id)) continue;
      notifiedReminderIds.current.add(reminder.id);
      const notice = new Notification('JARVIS reminder', { body: reminder.text });
      notice.onclick = () => window.focus();
    }
  }, [assistantReminders]);

  const enableDesktopAlerts = async (): Promise<boolean> => {
    if (typeof Notification === 'undefined') return false;
    const permission = await Notification.requestPermission();
    if (permission !== 'granted') return false;
    for (const reminder of assistantReminders) {
      if (reminder.status !== 'TRIGGERED' || notifiedReminderIds.current.has(reminder.id)) continue;
      notifiedReminderIds.current.add(reminder.id);
      const notice = new Notification('JARVIS reminder', { body: reminder.text });
      notice.onclick = () => window.focus();
    }
    return true;
  };

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const currentAudioRef = useRef<HTMLAudioElement | null>(null);
  const activeChatRequestRef = useRef<AbortController | null>(null);

  const refreshAssistantData = async () => {
    try {
      const [tRes, rRes, nRes, bRes] = await Promise.allSettled([
        getAssistantTasksApi(),
        getAssistantRemindersApi(false),
        getAssistantNotesApi(),
        getDailyBriefingApi(),
      ]);

      if (tRes.status === 'fulfilled' && tRes.value.success) {
        setAssistantTasks(tRes.value.tasks);
      }
      if (rRes.status === 'fulfilled' && rRes.value.success) {
        setAssistantReminders(rRes.value.reminders);
      }
      if (nRes.status === 'fulfilled' && nRes.value.success) {
        setAssistantNotes(nRes.value.notes);
      }
      if (bRes.status === 'fulfilled' && bRes.value.success) {
        setDailyBriefing(bRes.value.briefing);
      }
    } catch {
      // Ignore background refresh error
    }
  };

  const createNewTask = async (data: { title: string; description?: string; priority?: string; due_date?: string }) => {
    try {
      const res = await createAssistantTaskApi(data);
      if (res.success) {
        addActivityLog('info', `Task Created: "${res.task.title}"`);
        await refreshAssistantData();
      }
    } catch (err: any) {
      addActivityLog('error', 'Task Creation Error', err.message || String(err));
    }
  };

  const updateTaskStatus = async (id: string, status: string) => {
    try {
      const res = await updateAssistantTaskStatusApi(id, status);
      if (res.success) {
        addActivityLog('info', `Task Status Updated: "${res.task.title}" -> ${res.task.status}`);
        await refreshAssistantData();
      }
    } catch (err: any) {
      addActivityLog('error', 'Task Update Error', err.message || String(err));
    }
  };

  const removeTask = async (id: string) => {
    try {
      const res = await deleteAssistantTaskApi(id);
      if (res.success) {
        addActivityLog('info', `Task Removed (ID: ${id})`);
        await refreshAssistantData();
      }
    } catch (err: any) {
      addActivityLog('error', 'Task Deletion Error', err.message || String(err));
    }
  };

  const dismissReminder = async (id: string) => {
    try {
      await dismissAssistantReminderApi(id);
      await refreshAssistantData();
    } catch (err: any) {
      addActivityLog('error', 'Reminder Dismissal Error', err.message || String(err));
    }
  };

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'init-1',
      sender: 'jarvis',
      text: 'Greetings. I am JARVIS. Voice interaction, computer control, and local Ollama system active.',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);

  const [activityLogs, setActivityLogs] = useState<ActivityLogItem[]>([
    {
      id: 'log-1',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
      type: 'info',
      message: 'JARVIS Core initialized in IDLE state.',
    },
    {
      id: 'log-2',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
      type: 'info',
      message: 'Voice ready (local Faster Whisper STT + Windows SAPI TTS).',
    },
  ]);

  const [activeTask, setActiveTask] = useState<ActiveTask | null>(null);
  const [currentActionProgress, setCurrentActionProgress] = useState<ActionTimelineEntry | null>(null);

  const [systemMetrics, setSystemMetrics] = useState<SystemMetrics>(defaultSystemMetrics);

  useEffect(() => {
    let isMounted = true;

    const pollFast = async () => {
      try {
        const telem = await getSystemTelemetry();
        if (isMounted && telem.success) {
          setSystemMetrics({
            cpuUsage: telem.cpu_usage,
            ramUsageGB: telem.ram_usage_gb,
            ramTotalGB: telem.ram_total_gb,
            gpuUsage: telem.gpu_usage,
            gpuName: telem.gpu_name,
            storageUsedGB: telem.storage_used_gb,
            storageTotalGB: telem.storage_total_gb,
            networkKbps: telem.network_kbps,
            uptimeHours: telem.uptime_hours,
            isBackendConnected: telem.is_backend_connected,
          });
        }
      } catch {
        if (isMounted) {
          setSystemMetrics((prev) => ({
            ...prev,
            isBackendConnected: false,
          }));
        }
      }

      try {
        const taskRes = await getActiveTaskApi();
        if (isMounted && taskRes.success && taskRes.task) {
          setActiveTask(taskRes.task);
        }
      } catch {
        // Active task telemetry is optional.
      }

      try {
        const wwStatus = await getWakeWordStatus();
        if (isMounted && wwStatus.success) {
          setIsWakeWordListening(wwStatus.is_listening);
        }
      } catch {
        // Wake-word controls may be unavailable on this host.
      }

      try {
        const ksStatus = await getKillSwitchApi();
        if (isMounted) {
          setIsKillSwitchActive(ksStatus.kill_switch_active);
        }
      } catch {
        // Keep the current kill-switch indicator if the API is unavailable.
      }
    };

    pollFast();
    refreshAssistantData();

    const fastInterval = setInterval(pollFast, 3500);
    const slowInterval = setInterval(() => {
      if (isMounted) {
        refreshAssistantData();
      }
    }, 15000);

    return () => {
      isMounted = false;
      clearInterval(fastInterval);
      clearInterval(slowInterval);
    };
  }, []);

  const toggleWakeWordListening = async (enable?: boolean) => {
    try {
      const res = await toggleWakeWord(enable);
      if (res.success) {
        setIsWakeWordListening(res.is_listening);
        if (res.is_listening && jarvisState === 'idle') {
          setJarvisState('BACKGROUND_IDLE');
          addActivityLog('info', 'Background Wake-Word engine activated ("Jarvis", "Hey Jarvis").');
        } else if (!res.is_listening && jarvisState === 'BACKGROUND_IDLE') {
          setJarvisState('idle');
          addActivityLog('info', 'Background Wake-Word engine deactivated.');
        }
      }
    } catch (err: any) {
      addActivityLog('warning', 'WakeWord Toggle Notice', err.message || String(err));
    }
  };

  const toggleKillSwitch = async () => {
    try {
      const targetState = !isKillSwitchActive;
      const res = await setKillSwitchApi(targetState);
      setIsKillSwitchActive(res.kill_switch_active);
      addActivityLog(
        res.kill_switch_active ? 'warning' : 'info',
        `Automation Kill Switch is now ${res.kill_switch_active ? 'ACTIVATED' : 'DEACTIVATED'}.`,
        res.message
      );
    } catch (err: any) {
      addActivityLog('error', 'Kill Switch Toggle Error', err.message || String(err));
    }
  };

  const triggerEmergencyStop = async () => {
    try {
      addActivityLog('error', 'CRITICAL: Emergency Stop Triggered by User!');
      setJarvisState('idle');
      const res = await emergencyStopApi();
      addActivityLog('warning', 'Emergency Stop Executed', res.message);
      const stopMsg: ChatMessage = {
        id: Date.now().toString(),
        sender: 'system',
        text: '🚨 EMERGENCY STOP EXECUTED: All active autonomous tasks and background servers have been stopped.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, stopMsg]);
    } catch (err: any) {
      addActivityLog('error', 'Emergency Stop Failure', err.message || String(err));
    }
  };



  const addActivityLog = useCallback((type: ActivityLogItem['type'], message: string, details?: string) => {
    const newLog: ActivityLogItem = {
      id: Date.now().toString(),
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
      type,
      message,
      details,
    };
    setActivityLogs((prev) => [newLog, ...prev.slice(0, 49)]);
  }, []);

  const playSynthesizedVoice = async (text: string) => {
    try {
      const audioUrl = await synthesizeSpeech(text);
      if (currentAudioRef.current) {
        currentAudioRef.current.pause();
      }

      const audio = new Audio(audioUrl);
      currentAudioRef.current = audio;

      setJarvisState('speaking');
      addActivityLog('info', 'TTS Voice Playback initiated through speaker...');

      audio.onended = () => {
        setJarvisState('idle');
        addActivityLog('info', 'Voice playback completed.');
      };

      audio.onerror = () => {
        setJarvisState('idle');
      };

      await audio.play();
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : String(err);
      addActivityLog('warning', 'TTS Voice Synthesis Notice', msg);
      setJarvisState('idle');
    }
  };

  const sendMessage = async (userText: string, userConfirmed: boolean = false, approvalToken?: string) => {
    if (!userText.trim()) return;
    if (activeChatRequestRef.current && !activeChatRequestRef.current.signal.aborted) return;

    const requestController = new AbortController();
    activeChatRequestRef.current = requestController;
    setCurrentActionProgress(null);

    const trimmed = userText.trim();
    if (!userConfirmed) {
      const userMsg: ChatMessage = {
        id: Date.now().toString(),
        sender: 'user',
        text: trimmed,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, userMsg]);
      addActivityLog('info', `User Prompt: "${trimmed}"`);
    } else {
      addActivityLog('success', `User Confirmed Action Execution for Prompt: "${trimmed}"`);
    }

    setJarvisState('thinking');

    const historyPayload = messages.slice(-10).map((m) => ({
      role: m.sender === 'user' ? 'user' : 'assistant',
      content: m.text,
    }));
    const streamedMessageId = `${Date.now()}-stream`;
    const streamTimestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    try {
      if (!systemMetrics.isBackendConnected) {
        throw new ApiError('FastAPI backend service is offline. Please start the backend server.');
      }

      let streamedContent = '';
      const response = await streamChatMessage(
        trimmed,
        undefined,
        historyPayload,
        userConfirmed,
        approvalToken,
        requestController.signal,
        (token) => {
          streamedContent += token;
          setMessages((prev) => {
            const existingIndex = prev.findIndex((message) => message.id === streamedMessageId);
            if (existingIndex >= 0) {
              const updated = [...prev];
              updated[existingIndex] = { ...updated[existingIndex], text: streamedContent };
              return updated;
            }
            return [...prev, {
              id: streamedMessageId,
              sender: 'jarvis',
              text: streamedContent,
              timestamp: streamTimestamp,
            }];
          });
        },
        (progress) => {
          const timelineEntry: ActionTimelineEntry = {
            id: `${streamedMessageId}-${Date.now()}-${Math.random().toString(16).slice(2, 6)}`,
            stage: progress.stage,
            message: progress.message,
            toolName: progress.tool_name || undefined,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
          };
          setCurrentActionProgress(timelineEntry);
          setMessages((prev) => {
            const existingIndex = prev.findIndex((message) => message.id === streamedMessageId);
            if (existingIndex >= 0) {
              const updated = [...prev];
              const existingMessage = updated[existingIndex];
              updated[existingIndex] = {
                ...existingMessage,
                timeline: [...(existingMessage.timeline || []), timelineEntry],
              };
              return updated;
            }
            return [...prev, {
              id: streamedMessageId,
              sender: 'jarvis',
              text: '',
              timestamp: streamTimestamp,
              timeline: [timelineEntry],
            }];
          });
        },
      );
      if (activeChatRequestRef.current !== requestController) return;
      activeChatRequestRef.current = null;

      if (response.requires_confirmation && response.permission_request) {
        setCurrentActionProgress(null);
        setJarvisState('idle');
        const req = response.permission_request;
        setPendingPermission({
          sessionId: 'current_session',
          toolName: req.tool_name,
          permissionLevel: req.permission_level || 'CONFIRM_REQUIRED',
          description: req.action || `Execute tool '${req.tool_name}'`,
          arguments: req.arguments || {},
          originalPrompt: trimmed,
          approvalToken: req.approval_token || '',
        });
        addActivityLog('warning', `Permission Required for Tool: '${req.tool_name}'`);
        return;
      }

      if (response.success && response.message) {
        setCurrentActionProgress(null);
        addActivityLog('success', `AI Response generated via ${response.provider} (${response.model})`);

        setMessages((prev) => {
          const existingIndex = prev.findIndex((message) => message.id === streamedMessageId);
          if (existingIndex >= 0) {
            const updated = [...prev];
            updated[existingIndex] = { ...updated[existingIndex], text: response.message, model: response.model };
            return updated;
          }
          const jarvisMsg: ChatMessage = {
            id: (Date.now() + 1).toString(),
            sender: 'jarvis',
            text: response.message,
            timestamp: streamTimestamp,
            model: response.model,
          };
          return [...prev, jarvisMsg];
        });

        // Synthesize voice output for spoken interaction
        await playSynthesizedVoice(response.message);
      } else {
        throw new ApiError('No response content received from AI provider.');
      }
    } catch (err: any) {
      if (activeChatRequestRef.current !== requestController) return;
      activeChatRequestRef.current = null;
      if (err?.name === 'AbortError') {
        setCurrentActionProgress(null);
        setJarvisState('idle');
        addActivityLog('warning', 'Request cancelled by user.');
        setMessages((prev) => {
          const stoppedAt = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
          const updated = prev.map((message) => message.id === streamedMessageId
            ? {
                ...message,
                timeline: [...(message.timeline || []), {
                  id: `${streamedMessageId}-cancelled`,
                  stage: 'cancelled' as const,
                  message: 'Request stopped by you.',
                  timestamp: stoppedAt,
                }],
              }
            : message);
          return [...updated, {
          id: (Date.now() + 1).toString(),
          sender: 'system',
          text: 'Request stopped.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          }];
        });
        return;
      }
      setJarvisState('error');
      setCurrentActionProgress(null);
      const errDetail = err instanceof ApiError ? err.message : String(err);
      addActivityLog('error', 'Execution Error', errDetail);

      const errorMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'system',
        text: `⚠️ System Notice: ${errDetail}`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, errorMsg]);

      setTimeout(() => {
        setJarvisState('idle');
      }, 3000);
    } finally {
      if (activeChatRequestRef.current === requestController) activeChatRequestRef.current = null;
    }
  };

  const cancelCurrentRequest = () => {
    if (activeChatRequestRef.current && !activeChatRequestRef.current.signal.aborted) {
      setCurrentActionProgress(null);
      activeChatRequestRef.current.abort();
      addActivityLog('warning', 'Stopping the current request.');
      return;
    }
    if (currentAudioRef.current && !currentAudioRef.current.paused) {
      currentAudioRef.current.pause();
      setJarvisState('idle');
    }
  };

  const handlePermissionResponse = async (approved: boolean) => {
    if (!pendingPermission) return;
    const currentPerm = pendingPermission;
    setPendingPermission(null);

    if (approved) {
      if (!currentPerm.approvalToken) {
        addActivityLog('error', 'Approval token missing; action was not executed. Please submit the request again.');
        return;
      }
      await sendMessage(currentPerm.originalPrompt, true, currentPerm.approvalToken);
    } else {
      addActivityLog('warning', `User Denied Permission for Tool Execution: '${currentPerm.toolName}'`);
      const deniedMsg: ChatMessage = {
        id: Date.now().toString(),
        sender: 'system',
        text: `Permission DENIED by user for tool execution: '${currentPerm.toolName}'. Execution cancelled.`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, deniedMsg]);
    }
  };

  const toggleVoiceListening = async () => {
    if (jarvisState === 'listening') {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
        mediaRecorderRef.current.stop();
      }
    } else {
      try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
          throw new Error('Microphone access is not supported by your browser.');
        }

        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        
        let preferredType = 'audio/webm';
        if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
          preferredType = 'audio/webm;codecs=opus';
        } else if (MediaRecorder.isTypeSupported('audio/wav')) {
          preferredType = 'audio/wav';
        }

        const mediaRecorder = new MediaRecorder(stream, { mimeType: preferredType });
        mediaRecorderRef.current = mediaRecorder;
        audioChunksRef.current = [];

        mediaRecorder.ondataavailable = (event) => {
          if (event.data && event.data.size > 0) {
            audioChunksRef.current.push(event.data);
          }
        };

        mediaRecorder.onstop = async () => {
          stream.getTracks().forEach((track) => track.stop());
          const audioBlob = new Blob(audioChunksRef.current, { type: preferredType });

          if (audioBlob.size < 500) {
            addActivityLog('warning', 'Microphone recording was silent or empty.');
            setJarvisState('idle');
            return;
          }

          setJarvisState('thinking');
          addActivityLog('info', 'Transcribing microphone recording with local Faster Whisper...');

          try {
            const sttResult = await transcribeAudio(audioBlob);
            if (sttResult.success && sttResult.text) {
              addActivityLog('success', `Voice Transcribed: "${sttResult.text}"`);
              await sendMessage(sttResult.text);
            } else {
              throw new ApiError('Could not understand speech audio. Please speak clearly into the microphone.');
            }
          } catch (err: any) {
            setJarvisState('error');
            const errDetail = err instanceof ApiError ? err.message : String(err);
            addActivityLog('error', 'STT Error', errDetail);

            const sysErr: ChatMessage = {
              id: Date.now().toString(),
              sender: 'system',
              text: `⚠️ Voice Error: ${errDetail}`,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            };
            setMessages((prev) => [...prev, sysErr]);

            setTimeout(() => setJarvisState('idle'), 3000);
          }
        };

        mediaRecorder.start(250); // Collect data chunks every 250ms
        setJarvisState('listening');
        addActivityLog('info', 'Microphone active. Listening for user voice prompt...');
      } catch (err: any) {
        setJarvisState('error');
        const errMsg = err.name === 'NotAllowedError'
          ? 'Microphone permission denied. Please allow microphone access in your browser settings.'
          : err.message || 'No microphone detected.';
        addActivityLog('error', 'Microphone Error', errMsg);

        const sysErr: ChatMessage = {
          id: Date.now().toString(),
          sender: 'system',
          text: `⚠️ Microphone Error: ${errMsg}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
        setMessages((prev) => [...prev, sysErr]);

        setTimeout(() => setJarvisState('idle'), 3000);
      }
    }
  };

  const clearMessages = () => {
    setMessages([]);
    addActivityLog('info', 'Conversation history cleared.');
  };

  return (
    <JarvisContext.Provider
      value={{
        jarvisState,
        setJarvisState,
        activeTab,
        setActiveTab,
        isSidebarCollapsed,
        setIsSidebarCollapsed,
        messages,
        activityLogs,
        activeTask,
        currentActionProgress,
        systemMetrics,
        pendingPermission,
        isWakeWordListening,
        isKillSwitchActive,
        assistantTasks,
        assistantReminders,
        assistantNotes,
        dailyBriefing,
        refreshAssistantData,
        createNewTask,
        updateTaskStatus,
        removeTask,
        dismissReminder,
        enableDesktopAlerts,
        sendMessage,
        cancelCurrentRequest,
        handlePermissionResponse,
        toggleVoiceListening,
        toggleWakeWordListening,
        toggleKillSwitch,
        triggerEmergencyStop,
        clearMessages,
        addActivityLog,
      }}
    >
      {children}
    </JarvisContext.Provider>
  );
};

export const useJarvis = () => {
  const context = useContext(JarvisContext);
  if (!context) {
    throw new Error('useJarvis must be used within a JarvisProvider');
  }
  return context;
};
