export type PermissionLevel = 'SAFE' | 'CONFIRM_REQUIRED' | 'DANGEROUS';

export type AgentStatus =
  | 'IDLE'
  | 'PLANNING'
  | 'AWAITING_PERMISSION'
  | 'EXECUTING_TOOL'
  | 'OBSERVING'
  | 'COMPLETED'
  | 'FAILED';

export interface ActionContext {
  tool_name: string;
  permission_level: PermissionLevel;
  description: string;
  arguments: Record<string, any>;
}

export interface PermissionRequest {
  session_id: string;
  tool_name: string;
  permission_level: PermissionLevel;
  description: string;
  arguments: Record<string, any>;
}

export interface PlanStep {
  step_number: number;
  tool_name: string;
  arguments: Record<string, any>;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  observation?: string;
}

export interface AgentMessage {
  id: string;
  sender: 'user' | 'jarvis' | 'system';
  content: string;
  timestamp: string;
  plan_steps?: PlanStep[];
  permission_request?: PermissionRequest;
}

export interface SystemHealth {
  status: string;
  app: string;
  environment: string;
  llm_provider: string;
  ollama: {
    url: string;
    online: boolean;
    default_model: string;
  };
  database: {
    connected: boolean;
    name: string;
  };
}
