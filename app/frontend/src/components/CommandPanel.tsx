import { useState, type ReactNode } from 'react';
import type { AgentInfo, TaskInfo, DashboardState } from '../types';
import { TerminalTab } from './tabs/TerminalTab';
import { MonitorTab } from './tabs/MonitorTab';
import { TasksTab } from './tabs/TasksTab';
import { PortfolioTab } from './tabs/PortfolioTab';
import { ActivityTab } from './tabs/ActivityTab';

interface CommandPanelProps {
  selectedAgent: AgentInfo | undefined;
  agents: AgentInfo[];
  logs: string[];
  tasks: TaskInfo[];
  state: DashboardState | null;
  onSendMessage: (msg: string) => void;
}

interface TabDef {
  id: string;
  icon: string;
  label: string;
}

const TABS: TabDef[] = [
  { id: 'terminal', icon: '⊞', label: 'terminal' },
  { id: 'monitor', icon: '◇', label: 'monitor' },
  { id: 'tasks', icon: '✓', label: 'tasks' },
  { id: 'portfolio', icon: '◈', label: 'portfolio' },
  { id: 'activity', icon: '◎', label: 'activity' },
];

export function CommandPanel({ selectedAgent, agents, logs, tasks, state, onSendMessage }: CommandPanelProps) {
  const [activeTab, setActiveTab] = useState('terminal');
  const [queueMsg, setQueueMsg] = useState('');

  const agent = selectedAgent || agents[0];

  const handleSend = () => {
    if (queueMsg.trim()) {
      onSendMessage(queueMsg.trim());
      setQueueMsg('');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  let content: ReactNode;
  switch (activeTab) {
    case 'terminal':
      content = <TerminalTab logs={logs} agentName={agent?.name} />;
      break;
    case 'monitor':
      content = <MonitorTab agents={agents} />;
      break;
    case 'tasks':
      content = <TasksTab tasks={tasks} />;
      break;
    case 'portfolio':
      content = <PortfolioTab state={state} />;
      break;
    case 'activity':
      content = <ActivityTab logs={logs} agents={agents} />;
      break;
    default:
      content = <TerminalTab logs={logs} agentName={agent?.name} />;
  }

  return (
    <div className="command-panel">
      {/* Header */}
      <div className="command-header">
        <div>
          <div className="command-header-title">Command Center</div>
          <div className="command-header-status">
            <span className={`agent-status-dot ${agent?.status || 'idle'}`} />
            <span>{agent?.status || 'idle'}</span>
            <span style={{ marginLeft: 4 }}>{agent?.name} runs the floor</span>
          </div>
        </div>
        <span className="command-header-spacer" />
        <button className="command-header-btn">▶ auto</button>
        <button className="command-header-btn">◇ IDE</button>
      </div>

      {/* Control Row */}
      <div style={{ padding: '6px 12px', borderBottom: '1px solid var(--cream-border)' }}>
        <div className="control-row">
          <span className="control-label">Control</span>
          <button className="control-btn">pause</button>
          <button className="control-btn halt">halt</button>
        </div>
        <input
          className="dispatch-input"
          style={{ width: '100%' }}
          placeholder="steer this agent (injected as context, no typing into its terminal)..."
        />
      </div>

      {/* Tab Bar */}
      <div className="tab-bar">
        {TABS.map(tab => (
          <button
            key={tab.id}
            className={`tab-btn${activeTab === tab.id ? ' active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            <span className="tab-icon">{tab.icon}</span>
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="tab-content">
        {content}
      </div>

      {/* Message Queue */}
      <div className="message-queue">
        <div className="message-queue-label">Queue</div>
        <textarea
          className="message-queue-textarea"
          placeholder={`Message ${agent?.name || 'Michael'}`}
          value={queueMsg}
          onChange={e => setQueueMsg(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <div className="message-queue-actions">
          <button className="mq-btn">+ files</button>
          <button className="mq-btn">🎤 voice</button>
          <button className="mq-btn send" onClick={handleSend}>send →</button>
        </div>
      </div>
    </div>
  );
}
