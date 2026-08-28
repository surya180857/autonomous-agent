import type { DashboardState } from '../../types';

interface PortfolioTabProps {
  state: DashboardState | null;
}

export function PortfolioTab({ state }: PortfolioTabProps) {
  const capital = state?.capital ?? 0;
  const pnl = capital - 5.0; // rough P&L against initial
  const positions = state?.open_positions ?? [];

  return (
    <div className="portfolio-wrap">
      <div className="portfolio-stats">
        <div className="portfolio-stat">
          <div className="portfolio-stat-label">Capital</div>
          <div className="portfolio-stat-value">${capital.toFixed(4)}</div>
        </div>
        <div className="portfolio-stat">
          <div className="portfolio-stat-label">P&amp;L</div>
          <div className={`portfolio-stat-value ${pnl >= 0 ? 'positive' : 'negative'}`}>
            {pnl >= 0 ? '+' : ''}{pnl.toFixed(4)}
          </div>
        </div>
        <div className="portfolio-stat">
          <div className="portfolio-stat-label">Health</div>
          <div className="portfolio-stat-value">{state?.health_state || '—'}</div>
        </div>
        <div className="portfolio-stat">
          <div className="portfolio-stat-label">Survival</div>
          <div className="portfolio-stat-value">{(state?.survival_score ?? 0).toFixed(1)}%</div>
        </div>
        <div className="portfolio-stat">
          <div className="portfolio-stat-label">Cycles</div>
          <div className="portfolio-stat-value">{state?.cycle_count ?? 0}</div>
        </div>
        <div className="portfolio-stat">
          <div className="portfolio-stat-label">Confidence</div>
          <div className="portfolio-stat-value">{((state?.council_last_confidence ?? 0) * 100).toFixed(0)}%</div>
        </div>
      </div>

      {/* Activity */}
      <div style={{ marginBottom: 10 }}>
        <div className="monitor-section-title">Current Activity</div>
        <div style={{ fontSize: '11px', color: 'var(--ink-light)', padding: '4px 0' }}>
          {state?.current_activity || 'Idle'}
        </div>
      </div>

      {/* Open Positions */}
      <div className="monitor-section-title">Open Positions</div>
      {positions.length > 0 ? (
        <table className="positions-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Side</th>
              <th>Qty</th>
              <th>Entry</th>
              <th>Current</th>
              <th>P&amp;L</th>
            </tr>
          </thead>
          <tbody>
            {positions.map((pos: any, i: number) => (
              <tr key={i}>
                <td style={{ fontWeight: 600 }}>{pos.symbol || '—'}</td>
                <td>{pos.side || '—'}</td>
                <td>{pos.qty ?? '—'}</td>
                <td>{pos.entry_price?.toFixed(4) ?? '—'}</td>
                <td>{pos.current_price?.toFixed(4) ?? '—'}</td>
                <td style={{ color: (pos.pnl ?? 0) >= 0 ? 'var(--status-green)' : 'var(--status-red)' }}>
                  {pos.pnl?.toFixed(4) ?? '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div style={{ fontSize: '11px', color: 'var(--cream-border)', padding: '12px 0', textAlign: 'center' }}>
          No open positions
        </div>
      )}

      {/* Council Decision */}
      {state?.council_last_decision && (
        <div style={{ marginTop: 12 }}>
          <div className="monitor-section-title">Last Council Decision</div>
          <div style={{ fontSize: '11px', color: 'var(--ink-light)', padding: '4px 0' }}>
            {state.council_last_decision}
          </div>
        </div>
      )}
    </div>
  );
}
