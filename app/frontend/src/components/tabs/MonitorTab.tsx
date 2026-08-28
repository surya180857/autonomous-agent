import { useState } from 'react';
import type { AgentInfo } from '../../types';

interface MonitorTabProps {
  agents: AgentInfo[];
}

export function MonitorTab({ agents }: MonitorTabProps) {
  const [taskInput, setTaskInput] = useState('');

  const handleDispatch = async () => {
    if (!taskInput.trim()) return;
    try {
      await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: taskInput, agent: 'Michael' })
      });
      setTaskInput('');
    } catch (e) {
      console.error('Failed to dispatch task', e);
    }
  };

  return (
    <div className="monitor-wrap">
      {/* Dispatch */}
      <div className="monitor-section-title">Dispatch — via Michael</div>
      <div className="dispatch-row">
        <input
          className="dispatch-input"
          placeholder="Describe the task… (Michael decomposes, writes the card, and assigns)"
          value={taskInput}
          onChange={e => setTaskInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleDispatch()}
        />
        <button className="dispatch-btn" onClick={handleDispatch}>dispatch</button>
      </div>

      {/* Agents */}
      <div className="monitor-section-title">Agents</div>
      {agents.map(agent => {
        const budgetPct = agent.budgetLimit > 0 ? Math.min(100, (agent.budgetUsed / agent.budgetLimit) * 100) : 0;
        const ctxPct = agent.ctxLimit > 0 ? Math.min(100, (agent.ctxUsed / agent.ctxLimit) * 100) : 0;

        return (
          <div key={agent.id} className="agent-monitor-card">
            <div className="agent-monitor-header">
              <span className={`agent-status-dot ${agent.status}`} />
              <span className="agent-monitor-name">{agent.name} ({agent.role})</span>
              <span className={`agent-status-dot ${agent.status}`} />
              <span style={{ fontSize: '10px', color: 'var(--ink-muted)' }}>{agent.status}</span>
              <span style={{ marginLeft: 'auto', fontSize: '10px', color: 'var(--ink-muted)' }}>
                {agent.toolCalls} tool calls
              </span>
            </div>
            <div className="agent-monitor-path">Engine: {agent.engine}</div>

            {/* Budget bar */}
            <div className="progress-row">
              <span className="progress-label">budget</span>
              <div className="progress-bar">
                <div className="progress-fill budget" style={{ width: `${budgetPct}%` }} />
              </div>
              <span className="progress-value">{budgetPct.toFixed(0)}%</span>
            </div>

            {/* Context bar */}
            <div className="progress-row">
              <span className="progress-label">ctx</span>
              <div className="progress-bar">
                <div className="progress-fill ctx" style={{ width: `${ctxPct}%` }} />
              </div>
              <span className="progress-value">{ctxPct.toFixed(0)}%</span>
            </div>

            <div className="agent-monitor-actions">
              <button className="monitor-action-btn">restart &amp; continue</button>
              <button className="monitor-action-btn">set limit</button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
