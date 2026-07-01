import React, { useEffect, useState } from 'react';
import { KanbanPanel } from '../delegation/interface/KanbanPanel';
import { ActionLogPanel } from '../delegation/interface/ActionLogPanel';
import DelegationBridge from './DelegationBridge';

interface OpsViewProps {
  apiUrl: string;
  events: any[];
}

interface SchedulerState {
  enabled: boolean;
  interval_hours: number;
  last_run: string | null;
  next_run: string | null;
  last_error: string | null;
  history: Array<{ ts: string; result: any }>;
}

function SchedulerPanel({ apiUrl }: { apiUrl: string }) {
  const [state, setState] = useState<SchedulerState | null>(null);
  const [running, setRunning] = useState(false);
  const [intervalInput, setIntervalInput] = useState('24');

  const fetchState = () =>
    fetch(`${apiUrl}/api/scheduler`)
      .then(r => r.json())
      .then(d => { setState(d); setIntervalInput(String(d.interval_hours)); })
      .catch(() => {});

  useEffect(() => {
    fetchState();
    const t = setInterval(fetchState, 10000);
    return () => clearInterval(t);
  }, []);

  const toggle = async () => {
    const next = !state?.enabled;
    await fetch(`${apiUrl}/api/scheduler/configure`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: next, interval_hours: parseFloat(intervalInput) || 24 }),
    });
    fetchState();
  };

  const runNow = async () => {
    setRunning(true);
    await fetch(`${apiUrl}/api/run-cycle`, { method: 'POST' });
    setTimeout(() => { fetchState(); setRunning(false); }, 2000);
  };

  const setInterval_ = async () => {
    await fetch(`${apiUrl}/api/scheduler/configure`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ interval_hours: parseFloat(intervalInput) || 24, enabled: state?.enabled }),
    });
    fetchState();
  };

  const stepLabels: Record<string, string> = {
    prospect: '🔍 Prospect',
    outreach: '📧 Outreach',
    inbox: '📬 Inbox',
    contracts: '📄 Contracts',
    builds: '🏗 Builds',
  };

  return (
    <div style={{ padding: '1.25rem', borderBottom: '1px solid var(--border, #e5e7eb)' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
        <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '0.95rem', fontWeight: 700, margin: 0 }}>
          Autonomous Cycle
        </h2>

        {/* Enable/disable toggle */}
        <button
          onClick={toggle}
          style={{
            padding: '0.3rem 0.8rem', borderRadius: '999px', border: 'none', cursor: 'pointer',
            fontWeight: 700, fontSize: '0.75rem', letterSpacing: '0.05em',
            background: state?.enabled ? '#10b981' : '#6b7280', color: '#fff',
          }}
        >
          {state?.enabled ? '● RUNNING' : '○ PAUSED'}
        </button>

        {/* Interval */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.8rem' }}>
          <span style={{ color: 'var(--muted)' }}>Every</span>
          <input
            type="number"
            value={intervalInput}
            min="0.1"
            step="1"
            onChange={e => setIntervalInput(e.target.value)}
            onBlur={setInterval_}
            style={{
              width: '3.5rem', padding: '0.2rem 0.4rem', borderRadius: '6px',
              border: '1px solid var(--border, #d1d5db)', fontSize: '0.8rem', textAlign: 'center',
            }}
          />
          <span style={{ color: 'var(--muted)' }}>hours</span>
        </div>

        {/* Run now */}
        <button
          onClick={runNow}
          disabled={running}
          style={{
            padding: '0.3rem 0.8rem', borderRadius: '8px', border: 'none', cursor: 'pointer',
            fontWeight: 600, fontSize: '0.75rem', background: '#8b5cf6', color: '#fff',
            opacity: running ? 0.6 : 1,
          }}
        >
          {running ? '⏳ Running…' : '▶ Run Now'}
        </button>

        {/* Last run */}
        {state?.last_run && (
          <span style={{ fontSize: '0.72rem', color: 'var(--muted)' }}>
            Last: {new Date(state.last_run).toLocaleTimeString()}
          </span>
        )}
        {state?.last_error && (
          <span style={{ fontSize: '0.72rem', color: '#ef4444' }} title={state.last_error}>
            ⚠ Error
          </span>
        )}
      </div>

      {/* Cycle steps from last run */}
      {state?.last_result?.steps && (
        <div style={{ display: 'flex', gap: '0.6rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
          {Object.entries(state.last_result.steps).map(([key, val]: [string, any]) => (
            <div key={key} style={{
              padding: '0.25rem 0.6rem', borderRadius: '6px', fontSize: '0.72rem', fontWeight: 600,
              background: val.error ? '#fef2f2' : '#f0fdf4',
              color: val.error ? '#ef4444' : '#16a34a',
              border: `1px solid ${val.error ? '#fecaca' : '#bbf7d0'}`,
            }}>
              {stepLabels[key] || key}
              {val.error
                ? ' ✗'
                : key === 'prospect' ? ` +${val.new_leads ?? 0}`
                : key === 'outreach' ? ` ${val.sent ?? 0} sent`
                : key === 'inbox' ? ` ${val.processed ?? 0} replied`
                : key === 'contracts' ? ` ${val.sent ?? 0} sent`
                : key === 'builds' ? ` ${val.started ?? 0} started`
                : ' ✓'}
            </div>
          ))}
        </div>
      )}

      {/* History */}
      {state?.history && state.history.length > 0 && (
        <div style={{ marginTop: '0.75rem', fontSize: '0.72rem', color: 'var(--muted)' }}>
          {state.history.slice(0, 5).map((h, i) => (
            <span key={i} style={{ marginRight: '0.75rem' }}>
              {new Date(h.ts).toLocaleString()} — {
                Object.entries(h.result?.steps || {})
                  .map(([k, v]: [string, any]) => `${stepLabels[k] || k}${v.error ? '✗' : '✓'}`)
                  .join(' ')
              }
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default function OpsView({ apiUrl, events }: OpsViewProps) {
  return (
    <div style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden', background: 'var(--bg)' }}>
      <DelegationBridge apiUrl={apiUrl} events={events} />
      <ActionLogPanel />
      <div style={{ flex: 1, overflow: 'auto', minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        <SchedulerPanel apiUrl={apiUrl} />
        <div style={{ flex: 1, padding: '1.25rem' }}>
          <KanbanPanel height={Math.max(400, window.innerHeight - 320)} />
        </div>
      </div>
    </div>
  );
}
