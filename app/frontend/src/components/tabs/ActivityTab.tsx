import type { AgentInfo } from '../../types';

interface ActivityTabProps {
  logs: string[];
  agents: AgentInfo[];
}

export function ActivityTab({ logs, agents }: ActivityTabProps) {
  // Derive recent activity from logs + agent state
  const activities: { time: string; agent: string; action: string }[] = [];

  // From agent current actions
  for (const agent of agents) {
    if (agent.action) {
      activities.push({
        time: new Date().toLocaleTimeString('en-US', { hour12: false }),
        agent: agent.name,
        action: agent.action,
      });
    }
  }

  // From recent logs (last 20)
  const recent = logs.slice(-20);
  for (const log of recent) {
    const text = typeof log === 'string' ? log : JSON.stringify(log);
    let agentName = 'System';
    if (text.toLowerCase().includes('meta') || text.toLowerCase().includes('michael')) agentName = 'Michael';
    else if (text.toLowerCase().includes('risk') || text.toLowerCase().includes('dwight')) agentName = 'Dwight';
    else if (text.toLowerCase().includes('research') || text.toLowerCase().includes('jim')) agentName = 'Jim';

    // Extract timestamp if present
    const tsMatch = text.match(/\d{4}-\d{2}-\d{2}\s+(\d{2}:\d{2}:\d{2})/);
    const time = tsMatch ? tsMatch[1] : '';

    activities.push({ time, agent: agentName, action: text.slice(0, 120) });
  }

  return (
    <div style={{ padding: '10px 12px' }}>
      <div className="monitor-section-title">Live Activity</div>
      {activities.length === 0 && (
        <div style={{ fontSize: '11px', color: 'var(--cream-border)', textAlign: 'center', padding: 20 }}>
          No recent activity
        </div>
      )}
      {activities.map((act, i) => (
        <div
          key={i}
          style={{
            display: 'flex',
            gap: 8,
            padding: '4px 0',
            borderBottom: '1px solid var(--cream-border)',
            fontSize: '10px',
          }}
        >
          <span style={{ color: 'var(--ink-muted)', width: 50, flexShrink: 0 }}>{act.time}</span>
          <span style={{ fontWeight: 700, color: 'var(--accent-gold)', width: 60, flexShrink: 0, textTransform: 'uppercase' }}>
            {act.agent}
          </span>
          <span style={{ color: 'var(--ink-light)', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {act.action}
          </span>
        </div>
      ))}
    </div>
  );
}
