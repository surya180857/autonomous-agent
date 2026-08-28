import { useEffect, useRef } from 'react';
import type { AgentInfo } from '../types';
import type { OfficeCharacterName } from '../scene/office/cast';
import { paintPortrait, PORTRAIT_W, PORTRAIT_H } from '../scene/office/portraitArt';

interface AgentSidebarProps {
  agents: AgentInfo[];
  selectedId: string;
  onSelect: (id: string) => void;
  onAddClick?: () => void;
}

function AgentPortrait({ character, scale = 2, className }: { character: OfficeCharacterName; scale?: number; className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    canvas.width = PORTRAIT_W * scale;
    canvas.height = PORTRAIT_H * scale;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    paintPortrait(ctx, character, scale);
  }, [character, scale]);

  return <canvas ref={canvasRef} className={className} style={{ imageRendering: 'pixelated' }} />;
}

export function AgentSidebar({ agents, selectedId, onSelect, onAddClick }: AgentSidebarProps) {
  // Group by engine
  const groups = new Map<string, AgentInfo[]>();
  for (const a of agents) {
    const g = groups.get(a.engine) || [];
    g.push(a);
    groups.set(a.engine, g);
  }

  return (
    <div className="agent-sidebar">
      <div className="agent-sidebar-header">
        <button className="add-agent-btn" onClick={onAddClick}>+ agent</button>
      </div>
      <div className="agent-sidebar-list">
        {Array.from(groups.entries()).map(([engine, members], gi) => (
          <div key={engine}>
            {gi > 0 && <div className="agent-sidebar-divider">{engine}</div>}
            {members.map(agent => (
              <div
                key={agent.id}
                className={`agent-card${agent.id === selectedId ? ' selected' : ''}`}
                onClick={() => onSelect(agent.id)}
              >
                <AgentPortrait character={agent.character} scale={2} className="agent-portrait" />
                <div className="agent-info">
                  <div className="agent-name">{agent.name}</div>
                  <div className="agent-status-row">
                    <span className={`agent-status-dot ${agent.status}`} />
                    <span className="agent-status-label">{agent.status}</span>
                  </div>
                  <div className="agent-note">{agent.note}</div>
                </div>
                <div className="agent-card-actions">
                  <button className="agent-action-btn" title="Copy">📋</button>
                  <button className="agent-action-btn" title="Open">🔗</button>
                </div>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
