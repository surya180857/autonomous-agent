import type { TaskInfo } from '../../types';

interface TasksTabProps {
  tasks: TaskInfo[];
}

const COLUMNS = [
  { id: 'todo' as const, label: 'TODO', cls: 'todo', next: 'doing' },
  { id: 'doing' as const, label: 'DOING', cls: 'doing', next: 'done' },
  { id: 'blocked' as const, label: 'BLOCKED', cls: 'blocked', next: 'todo' },
  { id: 'done' as const, label: 'DONE', cls: 'done', next: 'todo' },
];

export function TasksTab({ tasks }: TasksTabProps) {
  const grouped = {
    todo: tasks.filter(t => t.status === 'todo'),
    doing: tasks.filter(t => t.status === 'doing'),
    blocked: tasks.filter(t => t.status === 'blocked'),
    done: tasks.filter(t => t.status === 'done'),
  };

  const total = tasks.length;

  const handleAdvance = async (taskId: number, nextStatus: string) => {
    try {
      await fetch(`/api/tasks/${taskId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: nextStatus })
      });
    } catch (e) {
      console.error('Failed to update task', e);
    }
  };

  return (
    <div style={{ padding: '8px 8px 4px', fontSize: '11px', color: 'var(--ink-muted)', borderBottom: '1px solid var(--cream-border)' }}>
      <span>{total} tasks</span>
      <span style={{ float: 'right', fontSize: '10px' }}>new work? dispatch it to Michael (monitor tab)</span>
      <div className="kanban-wrap" style={{ marginTop: 6 }}>
        {COLUMNS.map(col => (
          <div key={col.id} className="kanban-col">
            <div className={`kanban-col-header ${col.cls}`}>
              <span>{col.label}</span>
              <span>{grouped[col.id].length}</span>
            </div>
            <div className="kanban-col-body">
              {grouped[col.id].map(task => (
                <div 
                  key={task.id} 
                  className="kanban-card" 
                  onClick={() => handleAdvance(task.id, col.next)}
                  style={{ cursor: 'pointer' }}
                  title={`Click to move to ${col.next}`}
                >
                  <button className="kanban-card-close" onClick={(e) => { e.stopPropagation(); /* delete logic could go here */ }}>×</button>
                  <div>{task.title}</div>
                  {task.agent && <div className="kanban-card-agent">{task.agent}</div>}
                </div>
              ))}
              {grouped[col.id].length === 0 && (
                <div style={{ padding: 8, color: 'var(--cream-border)', textAlign: 'center', fontSize: '10px' }}>
                  No tasks
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
