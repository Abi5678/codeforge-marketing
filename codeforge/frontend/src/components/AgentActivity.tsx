import React from 'react';

interface AgentState {
  state: string;
  progress: number;
  result: any;
}

interface AgentActivityProps {
  progress: {
    oracle: AgentState;
    vulcan: AgentState;
    aegis: AgentState;
  };
}

const AGENTS = [
  { key: 'oracle', name: 'Oracle', role: 'Architect', color: '#8b5cf6', icon: 'O' },
  { key: 'vulcan', name: 'Vulcan', role: 'Builder', color: '#f59e0b', icon: 'V' },
  { key: 'aegis', name: 'Aegis', role: 'QA Agent', color: '#ef4444', icon: 'A' },
] as const;

function stateLabel(agent: string, s: AgentState): string {
  if (s.state === 'idle') return 'Waiting';
  if (s.state === 'done') return 'Complete';
  if (s.state === 'passed') return 'GATE PASSED';
  if (s.state === 'blocked') return 'GATE BLOCKED';
  if (agent === 'oracle') {
    if (s.state === 'scoring') return `Scoring architectures... ${s.result?.ranked?.join(', ') || ''}`;
  }
  if (agent === 'vulcan') {
    if (s.state === 'generating') return `Generating code... (attempt ${s.result?.attempt || 1})`;
    if (s.state === 'testing') return `Running tests... ${s.result?.passed || 0} passed`;
    if (s.state === 'retrying') return `Retry ${s.result?.attempt || 1}/3`;
  }
  if (agent === 'aegis') {
    if (s.state === 'scanning') return 'Security scan...';
    if (s.state === 'latency') return 'Measuring latency...';
  }
  return s.state;
}

function resultSummary(agent: string, s: AgentState): string {
  if (s.state !== 'done' && s.state !== 'passed') return '';
  if (agent === 'oracle') return `${s.result?.pattern} (${s.result?.score}/100)`;
  if (agent === 'vulcan') return `${s.result?.passed || 0} tests passed`;
  if (agent === 'aegis') {
    const lat = s.result?.latency;
    return lat ? `p95=${lat.p95}ms` : '';
  }
  return '';
}

export default function AgentActivity({ progress }: AgentActivityProps) {
  return (
    <div className="agent-activity">
      <h3>Agent Progress</h3>
      <div className="agent-cards">
        {AGENTS.map((agent, idx) => {
          const s = progress[agent.key];
          const isActive = s.state !== 'idle' && s.state !== 'done' && s.state !== 'passed' && s.state !== 'blocked';
          const isDone = s.state === 'done' || s.state === 'passed';
          const isBlocked = s.state === 'blocked';
          return (
            <React.Fragment key={agent.key}>
              {idx > 0 && (
                <div className={`agent-arrow ${isActive || isDone ? 'active' : ''}`}>
                  <svg viewBox="0 0 40 20" width="40" height="20">
                    <line x1="0" y1="10" x2="35" y2="10" stroke="currentColor" strokeWidth="2" strokeDasharray="4 3" />
                    <polygon points="35,5 40,10 35,15" fill="currentColor" />
                  </svg>
                </div>
              )}
              <div className={`agent-card ${isActive ? 'active' : ''} ${isDone ? 'done' : ''} ${isBlocked ? 'blocked' : ''}`}
                   style={{ '--agent-color': agent.color } as React.CSSProperties}>
                <div className="agent-card-icon" style={{ background: agent.color }}>{agent.icon}</div>
                <div className="agent-card-name">{agent.name}</div>
                <div className="agent-card-role">{agent.role}</div>
                <div className="agent-progress-bar">
                  <div className="agent-progress-fill" style={{ width: `${s.progress}%`, background: agent.color }} />
                </div>
                <div className="agent-card-status">{stateLabel(agent.key, s)}</div>
                {isDone && <div className="agent-card-result">{resultSummary(agent.key, s)}</div>}
              </div>
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}
