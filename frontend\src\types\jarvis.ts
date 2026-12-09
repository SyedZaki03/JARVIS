export type JarvisState =
  | 'idle'
  | 'BACKGROUND_IDLE'
  | 'listening'
  | 'thinking'
  | 'executing'
  | 'speaking'
  | 'ANALYZING_SCREEN'
  | 'error';

export type NavTab =
  | 'dashboard'
  | 'conversations'
  | 'tasks'
  | 'memory'
  | 'workspaces'
  | 'settings'
  | 'system'
  | 'about';

export type PermissionLevel = 'SAFE' | 'CONFIRM_REQUIRED' | 'DANGEROUS';

export interface ChatMessage {
  id: string;
  sender: 'user' | 'jarvis' | 'system';
  text: string;
  timestamp: string;
  model?: string;
  timeline?: ActionTimelineEntry[];
  toolCall?: {
    name: string;
    arguments: Record<string, any>;
    status: 'pending' | 'executing' | 'success' | 'failed';
  };
}

export interface ActionTimelineEntry {
  id: string;
  stage: 'info' | 'running' | 'success' | 'waiting' | 'error' | 'cancelled';
  message: string;
  toolName?: string;
  timestamp: string;
}

export interface ActivityLogItem {
  id: string;
  timestamp: string;
  type: 'info' | 'warning' | 'error' | 'success' | 'tool';
  message: string;
  details?: string;
}

export interface TaskStep {
  stepNumber: number;
  description: string;
  status: 'completed' | 'in_progress' | 'pending' | 'failed';
  toolName?: string;
}

export interface ActiveTask {
  id: string;
  title: string;
  status: 'planning' | 'executing' | 'completed' | 'failed';
  currentStep: number;
  totalSteps: number;
  steps: TaskStep[];
}

export interface SystemMetrics {
  cpuUsage: number;
  ramUsageGB: number;
  ramTotalGB: number;
  gpuUsage: number;
  gpuName: string;
  storageUsedGB: number;
  storageTotalGB: number;
  networkKbps: number;
  uptimeHours: number;
  isBackendConnected: boolean;
}

export interface WorkspaceItem {
  id: string;
  name: string;
  path: string;
  frontend_cmd: string;
  backend_cmd: string;
  test_cmd?: string;
  lint_cmd?: string;
  description?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

