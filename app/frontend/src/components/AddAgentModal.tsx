import { useState } from 'react';
import type { AgentInfo } from '../types';

interface AddAgentModalProps {
  onClose: () => void;
  onAdd: (agent: Partial<AgentInfo>) => void;
}

const CHARACTERS = [
  'pam', 'kevin', 'angela', 'oscar', 'stanley', 'phyllis', 'andy', 'kelly', 'ryan', 'toby', 'creed', 'meredith'
];

export function AddAgentModal({ onClose, onAdd }: AddAgentModalProps) {
  const [name, setName] = useState('');
  const [role, setRole] = useState('');
  const [character, setCharacter] = useState<AgentInfo['character']>('pam');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !role) return;

    const payload = {
      id: name.toLowerCase().replace(/\s+/g, '-'),
      name,
      role,
      character,
      status: 'idle',
      action: '',
      engine: 'Custom Worker',
      budgetUsed: 0,
      budgetLimit: 1000000,
      ctxUsed: 0,
      ctxLimit: 500000,
      toolCalls: 0,
      note: 'New hire'
    };

    try {
      await fetch('/api/agents', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      onAdd(payload as AgentInfo);
      onClose();
    } catch (err) {
      console.error('Failed to add agent', err);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <h2 style={{ margin: '0 0 16px 0', fontSize: '14px', borderBottom: '1px solid var(--cream-border)', paddingBottom: '8px' }}>
          Hire New Agent
        </h2>
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          
          <div>
            <label style={{ display: 'block', fontSize: '11px', marginBottom: '4px' }}>Name</label>
            <input 
              value={name} 
              onChange={e => setName(e.target.value)} 
              placeholder="e.g. Pam" 
              style={{ width: '100%', padding: '4px', background: 'var(--cream-light)', border: '1px solid var(--cream-border)' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '11px', marginBottom: '4px' }}>Role</label>
            <input 
              value={role} 
              onChange={e => setRole(e.target.value)} 
              placeholder="e.g. Data Analyst"
              style={{ width: '100%', padding: '4px', background: 'var(--cream-light)', border: '1px solid var(--cream-border)' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '11px', marginBottom: '4px' }}>Avatar</label>
            <select 
              value={character}
              onChange={e => setCharacter(e.target.value as any)}
              style={{ width: '100%', padding: '4px', background: 'var(--cream-light)', border: '1px solid var(--cream-border)' }}
            >
              {CHARACTERS.map(c => (
                <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
            <button type="button" onClick={onClose} style={{ flex: 1, padding: '6px', background: 'var(--cream-bg)', border: '1px solid var(--cream-border)' }}>Cancel</button>
            <button type="submit" style={{ flex: 1, padding: '6px', background: 'var(--ink-dark)', color: 'var(--cream-bg)', border: 'none' }}>Hire</button>
          </div>
        </form>
      </div>
    </div>
  );
}
