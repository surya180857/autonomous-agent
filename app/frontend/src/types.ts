export interface AgentInfo {
  id: string;
  name: string;
  role: string;
  character: 'michael' | 'dwight' | 'jim' | 'pam' | 'kevin' | 'angela' | 'oscar' | 'stanley' | 'phyllis' | 'andy' | 'kelly' | 'ryan' | 'toby' | 'creed' | 'meredith';
  status: 'idle' | 'active' | 'working' | 'error';
  action: string;
  engine: string;
  budgetUsed: number;
  budgetLimit: number;
  ctxUsed: number;
  ctxLimit: number;
  toolCalls: number;
  note: string;
}

export interface TaskInfo {
  id: number;
  title: string;
  status: 'todo' | 'doing' | 'blocked' | 'done';
  agent: string;
}

export interface DashboardState {
  capital: number;
  status: string;
  cycle_count: number;
  open_positions: any[];
  health_state: string;
  survival_score: number;
  mode: string;
  current_activity: string;
  active_models: string[];
  council_last_decision: string;
  council_last_confidence: number;
}

export const DEFAULT_AGENTS: AgentInfo[] = [
  {
    id: 'meta', name: 'Michael', role: 'Meta-Programmer', character: 'michael',
    status: 'idle', action: '', engine: 'Orchestrator',
    budgetUsed: 0, budgetLimit: 5000000, ctxUsed: 0, ctxLimit: 1000000,
    toolCalls: 0, note: 'runs the floor',
  },
  {
    id: 'risk', name: 'Dwight', role: 'Risk Governor', character: 'dwight',
    status: 'idle', action: '', engine: 'RiskEngine',
    budgetUsed: 0, budgetLimit: 3000000, ctxUsed: 0, ctxLimit: 1000000,
    toolCalls: 0, note: 'no note',
  },
  {
    id: 'research', name: 'Jim', role: 'Researcher', character: 'jim',
    status: 'idle', action: '', engine: 'MarketScanner',
    budgetUsed: 0, budgetLimit: 3000000, ctxUsed: 0, ctxLimit: 1000000,
    toolCalls: 0, note: 'no note',
  },
];
