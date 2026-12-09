export interface BackendHealthResponse {
  success: boolean;
  service: string;
  status: string;
}

export interface LocalAIHealthResponse {
  status: string;
  ollama: {
    online: boolean;
    ready: boolean;
    default_model: string;
    model_installed: boolean;
    installed_models: string[];
    error?: string | null;
    model_routing: {
      coding: { model: string; installed: boolean };
      general: { model: string; installed: boolean };
      default: { model: string; installed: boolean };
    };
  };
}

export async function getLocalAIHealth(): Promise<LocalAIHealthResponse> {
  return fetchWithTimeout<LocalAIHealthResponse>('/api/v1/health', { method: 'GET' }, 5000);
}

export interface ChatResponsePayload {
  success: boolean;
  message: string;
  provider: string;
  model: string;
  requires_confirmation?: boolean;
  permission_request?: {
    tool_name: string;
    permission_level: 'SAFE' | 'CONFIRM_REQUIRED' | 'DANGEROUS';
    arguments: Record<string, any>;
    action?: string;
    risk?: string;
    approval_token?: string;
  };
}

export interface ChatProgressPayload {
  stage: 'info' | 'running' | 'success' | 'waiting' | 'error';
  message: string;
  tool_name?: string | null;
}

export interface TranscribeResponsePayload {
  success: boolean;
  text: string;
  message?: string;
  filename?: string;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
    public isTimeout: boolean = false,
    public isNetworkError: boolean = false
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

const DEFAULT_TIMEOUT_MS = 60000;

async function fetchWithTimeout<T>(
  url: string,
  options: RequestInit = {},
  timeoutMs: number = DEFAULT_TIMEOUT_MS,
  requestSignal?: AbortSignal
): Promise<T> {
  const controller = new AbortController();
  const abortFromCaller = () => controller.abort();
  if (requestSignal?.aborted) controller.abort();
  else requestSignal?.addEventListener('abort', abortFromCaller, { once: true });
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        ...options.headers,
      },
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      let errDetail = `Server returned error status ${response.status}: ${response.statusText}`;
      try {
        const errJson = await response.json();
        if (errJson && errJson.detail) {
          errDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        }
      } catch {
        // Ignore json parse error for error body
      }
      throw new ApiError(errDetail, response.status);
    }

    try {
      const data = await response.json();
      return data as T;
    } catch {
      throw new ApiError(
        `Invalid JSON payload received from backend server at ${url}`,
        response.status
      );
    }
  } catch (err: any) {
    clearTimeout(timeoutId);

    if (err instanceof ApiError) {
      throw err;
    }

    if (err.name === 'AbortError' && requestSignal?.aborted) {
      throw new DOMException('Request cancelled by user.', 'AbortError');
    }

    if (err.name === 'AbortError') {
      throw new ApiError(
        `Request to ${url} timed out after ${Math.round(timeoutMs / 1000)}s`,
        undefined,
        true,
        false
      );
    }

    throw new ApiError(
      `Failed to connect to backend service at ${url}: ${err.message || 'Connection refused'}`,
      undefined,
      false,
      true
    );
  } finally {
    requestSignal?.removeEventListener('abort', abortFromCaller);
    clearTimeout(timeoutId);
  }
}

export async function checkBackendHealth(): Promise<BackendHealthResponse> {
  return fetchWithTimeout<BackendHealthResponse>('/api/health', { method: 'GET' }, 4000);
}

export async function sendChatMessage(
  message: string,
  model?: string,
  history?: Array<{ role: string; content: string }>,
  userConfirmed: boolean = false,
  approvalToken?: string,
  signal?: AbortSignal
): Promise<ChatResponsePayload> {
  return fetchWithTimeout<ChatResponsePayload>('/api/chat', {
    method: 'POST',
    body: JSON.stringify({
      message,
      model,
      chat_history: history,
      user_confirmed: userConfirmed,
      approval_token: approvalToken,
    }),
  }, 90000, signal);
}

export async function streamChatMessage(
  message: string,
  model: string | undefined,
  history: Array<{ role: string; content: string }> | undefined,
  userConfirmed: boolean,
  approvalToken: string | undefined,
  signal: AbortSignal,
  onToken: (text: string) => void,
  onProgress?: (progress: ChatProgressPayload) => void,
): Promise<ChatResponsePayload> {
  const controller = new AbortController();
  const abortFromCaller = () => controller.abort();
  if (signal.aborted) controller.abort();
  else signal.addEventListener('abort', abortFromCaller, { once: true });
  const timeoutId = window.setTimeout(() => controller.abort(), 90000);

  try {
    const response = await fetch('/api/chat/stream', {
      method: 'POST',
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/x-ndjson' },
      body: JSON.stringify({ message, model, chat_history: history, user_confirmed: userConfirmed, approval_token: approvalToken }),
    });

    if (!response.ok) {
      let detail = `Server returned error status ${response.status}: ${response.statusText}`;
      try {
        const body = await response.json();
        if (body?.detail) detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
      } catch { /* Use the HTTP status message. */ }
      throw new ApiError(detail, response.status);
    }
    if (!response.body) throw new ApiError('The server did not provide a response stream.');

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let completed: ChatResponsePayload | null = null;
    const processLine = (line: string) => {
      const cleanLine = line.trim();
      if (!cleanLine) return;
      const event = JSON.parse(cleanLine);
      if (event.type === 'token' && typeof event.text === 'string') onToken(event.text);
      if (event.type === 'progress' && typeof event.message === 'string') onProgress?.(event as ChatProgressPayload);
      if (event.type === 'complete') completed = event.response as ChatResponsePayload;
      if (event.type === 'error') throw new ApiError(event.message || 'The response stream failed.');
    };

    while (true) {
      const { done, value } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      lines.forEach(processLine);
      if (done) break;
    }
    if (buffer.trim()) processLine(buffer);
    if (!completed) throw new ApiError('The response stream ended before JARVIS completed the request.');
    return completed;
  } catch (err: any) {
    if (err instanceof ApiError) throw err;
    if (err?.name === 'AbortError' && signal.aborted) throw new DOMException('Request cancelled by user.', 'AbortError');
    if (err?.name === 'AbortError') throw new ApiError('The response timed out after 90 seconds.', undefined, true);
    throw new ApiError(`Failed to read the JARVIS response stream: ${err?.message || 'Connection lost.'}`, undefined, false, true);
  } finally {
    window.clearTimeout(timeoutId);
    signal.removeEventListener('abort', abortFromCaller);
  }
}

export async function transcribeAudio(audioBlob: Blob): Promise<TranscribeResponsePayload> {
  const formData = new FormData();
  formData.append('file', audioBlob, 'microphone_recording.wav');

  try {
    const response = await fetch('/api/v1/voice/transcribe', {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      let errDetail = `Transcription server error (${response.status})`;
      try {
        const errJson = await response.json();
        if (errJson && errJson.detail) errDetail = errJson.detail;
      } catch {
        // Keep the HTTP status when the error body is not JSON.
      }
      return {
        success: false,
        text: '',
        message: errDetail
      };
    }

    return await response.json();
  } catch (err: any) {
    return {
      success: false,
      text: '',
      message: `Failed to connect to voice transcription service: ${err.message || 'Network error'}`
    };
  }
}

export async function synthesizeSpeech(text: string): Promise<string> {
  const response = await fetch('/api/v1/voice/synthesize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });

  if (!response.ok) {
    let errDetail = `Synthesis error ${response.status}`;
    try {
      const errJson = await response.json();
      if (errJson && errJson.detail) errDetail = errJson.detail;
    } catch {
      // Keep the HTTP status when the error body is not JSON.
    }
    throw new ApiError(errDetail, response.status);
  }

  const audioBlob = await response.blob();
  return URL.createObjectURL(audioBlob);
}

export interface WakeWordResponsePayload {
  success: boolean;
  is_listening: boolean;
  wake_phrases: string[];
}

export async function getWakeWordStatus(): Promise<WakeWordResponsePayload> {
  return fetchWithTimeout<WakeWordResponsePayload>('/api/v1/wakeword/status', { method: 'GET' }, 4000);
}

export async function toggleWakeWord(enable?: boolean): Promise<WakeWordResponsePayload> {
  return fetchWithTimeout<WakeWordResponsePayload>('/api/v1/wakeword/toggle', {
    method: 'POST',
    body: JSON.stringify({ enable }),
  }, 5000);
}

export interface MemoryItem {
  id: string;
  category: 'preference' | 'fact' | 'long_term' | 'task' | 'conversation' | string;
  content: string;
  key?: string;
  value?: string;
  source: string;
  created_at: string;
}

export interface ListMemoriesResponse {
  success: boolean;
  count: number;
  memories: MemoryItem[];
}

export async function getMemories(category?: string, query?: string): Promise<ListMemoriesResponse> {
  const params = new URLSearchParams();
  if (category) params.append('category', category);
  if (query) params.append('query', query);
  const queryString = params.toString() ? `?${params.toString()}` : '';
  return fetchWithTimeout<ListMemoriesResponse>(`/api/v1/memory${queryString}`, { method: 'GET' }, 5000);
}

export async function addMemory(
  content: string,
  category: string = 'fact',
  key?: string,
  value?: string
): Promise<{ success: boolean; memory: MemoryItem }> {
  return fetchWithTimeout<{ success: boolean; memory: MemoryItem }>('/api/v1/memory', {
    method: 'POST',
    body: JSON.stringify({ content, category, key, value }),
  }, 5000);
}

export async function deleteMemory(memoryId: string): Promise<{ success: boolean }> {
  return fetchWithTimeout<{ success: boolean }>(`/api/v1/memory/${memoryId}`, {
    method: 'DELETE',
  }, 5000);
}

export async function clearMemories(): Promise<{ success: boolean; count: number }> {
  return fetchWithTimeout<{ success: boolean; count: number }>('/api/v1/memory', {
    method: 'DELETE',
  }, 5000);
}

export interface TelemetryResponsePayload {
  success: boolean;
  cpu_usage: number;
  ram_usage_gb: number;
  ram_total_gb: number;
  gpu_usage: number;
  gpu_name: string;
  storage_used_gb: number;
  storage_total_gb: number;
  network_kbps: number;
  uptime_hours: number;
  is_backend_connected: boolean;
}

export async function getSystemTelemetry(): Promise<TelemetryResponsePayload> {
  return fetchWithTimeout<TelemetryResponsePayload>('/api/v1/system/telemetry', { method: 'GET' }, 3000);
}

export async function getActiveTaskApi(): Promise<{ success: boolean; task: any }> {
  return fetchWithTimeout<{ success: boolean; task: any }>('/api/v1/system/active_task', { method: 'GET' }, 3000);
}

export async function getWorkspaces(): Promise<{ success: boolean; workspaces: any[]; active_workspace: any }> {
  return fetchWithTimeout<{ success: boolean; workspaces: any[]; active_workspace: any }>('/api/v1/workspaces', { method: 'GET' }, 4000);
}

export async function createWorkspace(data: { name: string; path: string; frontend_cmd?: string; backend_cmd?: string; description?: string }): Promise<{ success: boolean; workspace: any }> {
  return fetchWithTimeout<{ success: boolean; workspace: any }>('/api/v1/workspaces', {
    method: 'POST',
    body: JSON.stringify(data),
  }, 5000);
}

export async function selectWorkspace(identifier: string): Promise<{ success: boolean; workspace: any }> {
  return fetchWithTimeout<{ success: boolean; workspace: any }>(`/api/v1/workspaces/${identifier}/select`, {
    method: 'POST',
  }, 5000);
}

export type WorkspaceStartResponse = {
  success: boolean;
  requires_confirmation?: boolean;
  permission_request?: {
    name: string;
    path: string;
    backend_command: string;
    frontend_command: string;
    approval_token: string;
  };
  steps?: any[];
  message: string;
};

export async function startWorkspaceOrchestration(workspaceIdentifier: string, approvalToken?: string): Promise<WorkspaceStartResponse> {
  return fetchWithTimeout<WorkspaceStartResponse>('/api/v1/developer/workspace/start', {
    method: 'POST',
    body: JSON.stringify({ workspace_identifier: workspaceIdentifier, approval_token: approvalToken }),
  }, 10000);
}

export async function emergencyStopApi(): Promise<{ status: string; message: string; stopped_processes: any[] }> {
  return fetchWithTimeout<{ status: string; message: string; stopped_processes: any[] }>('/api/v1/security/emergency-stop', {
    method: 'POST',
  }, 5000);
}

export async function setKillSwitchApi(active: boolean): Promise<{ kill_switch_active: boolean; message: string }> {
  return fetchWithTimeout<{ kill_switch_active: boolean; message: string }>('/api/v1/security/kill-switch', {
    method: 'POST',
    body: JSON.stringify({ active }),
  }, 5000);
}

export async function getKillSwitchApi(): Promise<{ kill_switch_active: boolean }> {
  return fetchWithTimeout<{ kill_switch_active: boolean }>('/api/v1/security/kill-switch', {
    method: 'GET',
  }, 3000);
}

export async function getAuditLogsApi(limit: number = 50): Promise<any[]> {
  return fetchWithTimeout<any[]>(`/api/v1/security/audit-logs?limit=${limit}`, {
    method: 'GET',
  }, 5000);
}

export interface AssistantTask {
  id: string;
  title: string;
  description: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';
  status: 'TODO' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED';
  due_date?: string;
  created_date: string;
}

export interface AssistantReminder {
  id: string;
  text: string;
  remind_at: string;
  status: 'PENDING' | 'TRIGGERED' | 'DISMISSED';
  created_at: string;
}

export interface AssistantNote {
  id: string;
  title: string;
  content: string;
  tags: string[];
  created_at: string;
}

export async function getAssistantTasksApi(status?: string): Promise<{ success: boolean; tasks: AssistantTask[]; count: number }> {
  const queryStr = status ? `?status=${status}` : '';
  return fetchWithTimeout<{ success: boolean; tasks: AssistantTask[]; count: number }>(`/api/v1/assistant/tasks${queryStr}`, { method: 'GET' }, 4000);
}

export async function createAssistantTaskApi(data: { title: string; description?: string; priority?: string; due_date?: string }): Promise<{ success: boolean; task: AssistantTask }> {
  return fetchWithTimeout<{ success: boolean; task: AssistantTask }>('/api/v1/assistant/tasks', {
    method: 'POST',
    body: JSON.stringify(data),
  }, 5000);
}

export async function updateAssistantTaskStatusApi(taskId: string, status: string): Promise<{ success: boolean; task: AssistantTask }> {
  return fetchWithTimeout<{ success: boolean; task: AssistantTask }>(`/api/v1/assistant/tasks/${taskId}`, {
    method: 'PUT',
    body: JSON.stringify({ status }),
  }, 5000);
}

export async function deleteAssistantTaskApi(taskId: string): Promise<{ success: boolean }> {
  return fetchWithTimeout<{ success: boolean }>(`/api/v1/assistant/tasks/${taskId}`, {
    method: 'DELETE',
  }, 5000);
}

export async function getAssistantRemindersApi(pendingOnly: boolean = true): Promise<{ success: boolean; reminders: AssistantReminder[]; count: number }> {
  return fetchWithTimeout<{ success: boolean; reminders: AssistantReminder[]; count: number }>(`/api/v1/assistant/reminders?pending_only=${pendingOnly}`, { method: 'GET' }, 4000);
}

export async function dismissAssistantReminderApi(reminderId: string): Promise<{ success: boolean; reminder: AssistantReminder }> {
  return fetchWithTimeout<{ success: boolean; reminder: AssistantReminder }>(`/api/v1/assistant/reminders/${reminderId}/dismiss`, {
    method: 'POST',
  }, 4000);
}

export async function getAssistantNotesApi(query?: string): Promise<{ success: boolean; notes: AssistantNote[]; count: number }> {
  const queryStr = query ? `?query=${encodeURIComponent(query)}` : '';
  return fetchWithTimeout<{ success: boolean; notes: AssistantNote[]; count: number }>(`/api/v1/assistant/notes${queryStr}`, { method: 'GET' }, 4000);
}

export async function getDailyBriefingApi(): Promise<{ success: boolean; briefing: any }> {
  return fetchWithTimeout<{ success: boolean; briefing: any }>('/api/v1/assistant/briefing', { method: 'GET' }, 5000);
}






