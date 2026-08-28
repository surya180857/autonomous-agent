import { useEffect, useState, useCallback } from 'react';
import './App.css';
import { TitleBar } from './components/TitleBar';
import { AgentSidebar } from './components/AgentSidebar';
import { CommandPanel } from './components/CommandPanel';
import { AddAgentModal } from './components/AddAgentModal';
import { OfficeScene } from './OfficeScene';
import type { AgentInfo, TaskInfo, DashboardState } from './types';
import { DEFAULT_AGENTS } from './types';

function App() {
  const [state, setState] = useState<DashboardState | null>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [agents, setAgents] = useState<AgentInfo[]>(DEFAULT_AGENTS);
  const [isAddAgentOpen, setIsAddAgentOpen] = useState(false);
  const tasks = (state as any)?.tasks || [];
  const [selectedAgentId, setSelectedAgentId] = useState('meta');

  // WebSocket connection
  useEffect(() => {
    const wsUrl = window.location.protocol === 'https:'
      ? `wss://${window.location.host}/ws`
      : `ws://localhost:8000/ws`;

    let ws: WebSocket;
    let reconnectTimer: ReturnType<typeof setTimeout>;

    const connect = () => {
      ws = new WebSocket(wsUrl);

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'update') {
            setState(data.state);
            if (data.logs) {
              setLogs(prev => {
                const next = [...prev, ...data.logs];
                return next.slice(-200); // Keep last 200
              });
            }
            // Update agent statuses from backend state
            if (data.state) {
              setAgents(prev => prev.map(a => {
                const status = data.state.status || '';
                if (a.id === 'research' && (status.includes('Scan') || status.includes('Research'))) {
                  return { ...a, status: 'active' as const, action: 'Researching market...' };
                } else if (a.id === 'risk' && status.includes('Risk')) {
                  return { ...a, status: 'active' as const, action: 'Calculating VaR...' };
                } else if (a.id === 'meta' && status.includes('Review')) {
                  return { ...a, status: 'active' as const, action: 'Reviewing strategy...' };
                }
                return { ...a, status: 'idle' as const, action: '' };
              }));
            }
          }
        } catch {
          // ignore parse errors
        }
      };

      ws.onclose = () => {
        reconnectTimer = setTimeout(connect, 3000);
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connect();

    return () => {
      clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, []);

  const handleSendMessage = useCallback(async (msg: string) => {
    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg }),
      });
      const data = await res.json();
      if (data.reply) {
        setLogs(prev => [...prev, `> ${msg}`, `← ${data.reply}`]);
      }
    } catch {
      setLogs(prev => [...prev, `> ${msg}`, '← [Error: could not reach agent]']);
    }
  }, []);

  const selectedAgent = agents.find(a => a.id === selectedAgentId);

  return (
    <div className="app-shell">
      <TitleBar />
      <div className="app-body">
        {/* Left: Agent Sidebar */}
        <AgentSidebar
          agents={agents}
          selectedId={selectedAgentId}
          onSelect={setSelectedAgentId}
          onAddClick={() => setIsAddAgentOpen(true)}
        />

        {/* Center: Office Floor */}
        <div className="office-floor-wrap">
          <div className="office-canvas">
            <OfficeScene agentState={state} logs={logs} />
          </div>
          <div className="office-status-bar">
            <span>🧠</span>
            <span className="memory-tag">memory · {((state?.capital ?? 0) * 1000).toFixed(0)}kb</span>
            <span>|</span>
            <span>cycle {state?.cycle_count ?? 0}</span>
            <span>|</span>
            <span>{state?.mode || 'autonomous'}</span>
          </div>
          {/* Bottom Agent Bar */}
          <div className="agent-bar">
            {agents.map(agent => (
              <div
                key={agent.id}
                className={`agent-bar-item${agent.id === selectedAgentId ? ' selected' : ''}`}
                onClick={() => setSelectedAgentId(agent.id)}
              >
                <span className={`agent-status-dot ${agent.status}`} />
                <span className="agent-bar-name">{agent.name}</span>
                <span className="agent-bar-engine">{agent.engine}</span>
                <span className={`agent-status-dot ${agent.status}`} />
                <span style={{ fontSize: '9px', color: 'var(--ink-muted)' }}>{agent.status}</span>
              </div>
            ))}
            <div className="agent-bar-add" onClick={() => setIsAddAgentOpen(true)}>+ add agent</div>
          </div>
        </div>

        {/* Right: Command Panel */}
        <CommandPanel
          selectedAgent={selectedAgent}
          agents={agents}
          logs={logs}
          tasks={tasks}
          state={state}
          onSendMessage={handleSendMessage}
        />
      </div>

      {isAddAgentOpen && (
        <AddAgentModal 
          onClose={() => setIsAddAgentOpen(false)}
          onAdd={(newAgent) => setAgents(prev => [...prev, newAgent as AgentInfo])}
        />
      )}
    </div>
  );
}

export default App;
