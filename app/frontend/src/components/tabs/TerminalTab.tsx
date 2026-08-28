import { useRef, useEffect, useState } from 'react';

interface TerminalTabProps {
  logs: string[];
  agentName?: string;
}

export function TerminalTab({ logs, agentName }: TerminalTabProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [autoScroll, setAutoScroll] = useState(true);

  useEffect(() => {
    if (autoScroll && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [logs, autoScroll]);

  const handleScroll = () => {
    if (!scrollRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = scrollRef.current;
    setAutoScroll(scrollHeight - scrollTop - clientHeight < 40);
  };

  const classifyLog = (line: string): string => {
    const lower = typeof line === 'string' ? line.toLowerCase() : '';
    if (lower.includes('error') || lower.includes('fail')) return 'error';
    if (lower.includes('warning') || lower.includes('warn')) return 'warning';
    if (lower.includes('buy') || lower.includes('sell') || lower.includes('trade') || lower.includes('execute')) return 'action';
    return 'info';
  };

  const formatLog = (log: string | object): string => {
    if (typeof log === 'object') {
      const obj = log as any;
      if (obj.msg) return obj.msg;
      return JSON.stringify(log);
    }
    return String(log);
  };

  const filteredLogs = logs.filter(log => {
    if (!agentName || agentName === 'Michael') return true; // Michael sees everything
    const text = formatLog(log).toLowerCase();
    if (agentName === 'Dwight' && (text.includes('risk') || text.includes('governor'))) return true;
    if (agentName === 'Jim' && (text.includes('scan') || text.includes('research') || text.includes('news'))) return true;
    
    // For dynamically added agents, just check if their name is in the log
    if (text.includes(agentName.toLowerCase())) return true;

    return false;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div
        ref={scrollRef}
        className="terminal-wrap"
        style={{ flex: 1, overflowY: 'auto' }}
        onScroll={handleScroll}
      >
        <div className="term-header">
          <span className="term-dot" />
          <span>live · pty pty-{agentName?.toLowerCase() || 'god'}</span>
        </div>

        {filteredLogs.length === 0 && (
          <div className="log-line info" style={{ color: '#666' }}>
            Waiting for {agentName} activity...
          </div>
        )}

        {filteredLogs.map((log, i) => {
          const text = formatLog(log);
          const cls = classifyLog(text);
          return (
            <div key={i} className={`log-line ${cls}`}>
              {cls === 'action' && <span className="bullet">●</span>}
              {cls === 'warning' && <span className="bullet">●</span>}
              {cls === 'error' && <span className="bullet">✗</span>}
              {text}
            </div>
          );
        })}
      </div>

      {!autoScroll && (
        <button
          className="jump-bottom-btn"
          onClick={() => {
            setAutoScroll(true);
            scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
          }}
        >
          Jump to bottom (click) ↓
        </button>
      )}

      <div className="terminal-ctx-bar">
        <span>ctx 205k/1000k (21%)</span>
        <span style={{ marginLeft: 'auto' }}>/rc</span>
      </div>
    </div>
  );
}
