import React, { useEffect, useRef, useState } from 'react';

interface AgentState {
  state: string;
  progress: number;
  result?: any;
}

interface OfficeViewProps {
  agentProgress: {
    oracle?: AgentState;
    vulcan?: AgentState;
    aegis?: AgentState;
  } | null;
  pnl: any;
  events: any[];
}

const AGENTS = [
  {
    key: 'oracle',
    name: 'Oracle',
    role: 'Architect',
    color: '#8b5cf6',
    colorLight: 'rgba(139,92,246,0.15)',
    initial: 'O',
    desk: { x: 120, y: 160 },
    monitor: { x: 108, y: 130 },
    bubble: { x: 195, y: 105 },
  },
  {
    key: 'vulcan',
    name: 'Vulcan',
    role: 'Builder',
    color: '#f59e0b',
    colorLight: 'rgba(245,158,11,0.15)',
    initial: 'V',
    desk: { x: 440, y: 160 },
    monitor: { x: 428, y: 130 },
    bubble: { x: 515, y: 105 },
  },
  {
    key: 'aegis',
    name: 'Aegis',
    role: 'QA Agent',
    color: '#ef4444',
    colorLight: 'rgba(239,68,68,0.15)',
    initial: 'A',
    desk: { x: 760, y: 160 },
    monitor: { x: 748, y: 130 },
    bubble: { x: 835, y: 105 },
  },
];

function stateLabel(agent: { key: string }, s: AgentState | undefined): string {
  if (!s || s.state === 'idle') return 'Waiting…';
  const st = s.state;
  if (agent.key === 'oracle') {
    if (st === 'scoring') return 'Scoring architectures…';
    if (st === 'done') return `✓ ${s.result?.pattern || 'monolith'} (${s.result?.score || 95}/100)`;
  }
  if (agent.key === 'vulcan') {
    if (st === 'generating') return 'Generating code…';
    if (st === 'testing') return `Running tests… ${s.result?.passed || 0} passed`;
    if (st === 'retrying') return `Retrying (attempt ${s.result?.attempt || 2})`;
    if (st === 'done') return `✓ ${s.result?.passed || 4} tests passed`;
  }
  if (agent.key === 'aegis') {
    if (st === 'scanning') return 'Security scan…';
    if (st === 'latency') return `Latency p95=${s.result?.p95 || '4ms'}`;
    if (st === 'passed') return '✓ GATE PASSED';
    if (st === 'blocked') return '✗ GATE BLOCKED';
    if (st === 'done') return `✓ p95=${s.result?.p95 || '4.01ms'}`;
  }
  return st;
}

function isActive(s: AgentState | undefined) {
  return s && s.state !== 'idle';
}

function isDone(s: AgentState | undefined) {
  return s && (s.state === 'done' || s.state === 'passed');
}

export default function OfficeView({ agentProgress, pnl, events }: OfficeViewProps) {
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const id = setInterval(() => setTick(t => t + 1), 800);
    return () => clearInterval(id);
  }, []);

  const prog = agentProgress || {};
  const oracle = prog.oracle;
  const vulcan = prog.vulcan;
  const aegis = prog.aegis;

  const anyActive = isActive(oracle) || isActive(vulcan) || isActive(aegis);
  const allDone = isDone(oracle) && isDone(vulcan) && isDone(aegis);

  const recentEvents = events.slice(0, 5);

  return (
    <div className="office-scene">
      {/* Header strip */}
      <div className="office-header">
        <div className="office-title">CodeForge HQ</div>
        <div className="office-status-row">
          {allDone && <span className="office-tag done">Build Complete ✓</span>}
          {anyActive && !allDone && <span className="office-tag active">In Progress</span>}
          {!anyActive && <span className="office-tag idle">Standing By</span>}
          {pnl && (
            <span className="office-tag revenue">Revenue: ${pnl.earned?.toLocaleString()}</span>
          )}
        </div>
      </div>

      {/* Body: floor + sidebar side-by-side */}
      <div className="office-body">
      {/* Main SVG floor plan */}
      <div className="office-floor-wrap">
        <svg
          viewBox="0 0 980 420"
          className="office-svg"
          xmlns="http://www.w3.org/2000/svg"
        >
          {/* Floor */}
          <rect x="0" y="0" width="980" height="420" fill="var(--bg)" rx="24" />

          {/* Floor grid lines — subtle */}
          {Array.from({ length: 10 }).map((_, i) => (
            <line key={`h${i}`} x1="0" y1={i * 42} x2="980" y2={i * 42}
              stroke="rgb(163 177 198 / 0.18)" strokeWidth="1" />
          ))}
          {Array.from({ length: 24 }).map((_, i) => (
            <line key={`v${i}`} x1={i * 42} y1="0" x2={i * 42} y2="420"
              stroke="rgb(163 177 198 / 0.18)" strokeWidth="1" />
          ))}

          {/* Meeting table center */}
          <rect x="370" y="280" width="240" height="110" rx="20"
            fill="var(--bg)"
            style={{ filter: 'drop-shadow(4px 4px 8px rgb(163 177 198 / 0.55)) drop-shadow(-4px -4px 8px rgba(255,255,255,0.5))' }} />
          <text x="490" y="322" textAnchor="middle" fill="var(--muted)"
            fontSize="10" fontWeight="700" letterSpacing="1" textDecoration="">
            MEETING
          </text>
          <text x="490" y="338" textAnchor="middle" fill="var(--muted)"
            fontSize="10" fontWeight="700" letterSpacing="1">
            TABLE
          </text>
          {/* Chair dots around table */}
          {[
            [415, 272], [465, 272], [515, 272], [565, 272],
            [415, 398], [465, 398], [515, 398], [565, 398],
            [362, 305], [362, 350],
            [618, 305], [618, 350],
          ].map(([cx, cy], i) => (
            <circle key={i} cx={cx} cy={cy} r="9"
              fill="var(--bg)"
              style={{ filter: 'drop-shadow(2px 2px 4px rgb(163 177 198 / 0.5)) drop-shadow(-2px -2px 4px rgba(255,255,255,0.4))' }} />
          ))}

          {/* Flow arrows between agents */}
          {[
            { x1: 248, y1: 195, x2: 390, y2: 195 },
            { x1: 568, y1: 195, x2: 710, y2: 195 },
          ].map((arrow, i) => {
            const active = i === 0 ? isDone(oracle) : isDone(vulcan);
            return (
              <g key={i}>
                <line
                  x1={arrow.x1} y1={arrow.y1} x2={arrow.x2} y2={arrow.y2}
                  stroke={active ? 'var(--accent)' : 'rgb(163 177 198 / 0.4)'}
                  strokeWidth="2.5"
                  strokeDasharray={active ? 'none' : '6 4'}
                />
                <polygon
                  points={`${arrow.x2},${arrow.y1 - 7} ${arrow.x2 + 14},${arrow.y1} ${arrow.x2},${arrow.y1 + 7}`}
                  fill={active ? 'var(--accent)' : 'rgb(163 177 198 / 0.4)'}
                />
              </g>
            );
          })}

          {/* Agent workstations */}
          {AGENTS.map((agent) => {
            const state = prog[agent.key as keyof typeof prog];
            const active = isActive(state);
            const done = isDone(state);
            const glowColor = done ? 'var(--success)' : active ? agent.color : 'transparent';
            const label = stateLabel(agent, state);
            const pct = state?.progress || 0;

            return (
              <g key={agent.key}>
                {/* Desk surface */}
                <rect
                  x={agent.desk.x - 75}
                  y={agent.desk.y - 40}
                  width={150}
                  height={110}
                  rx="16"
                  fill="var(--bg)"
                  style={{
                    filter: active || done
                      ? `drop-shadow(4px 4px 8px rgb(163 177 198 / 0.55)) drop-shadow(-4px -4px 8px rgba(255,255,255,0.5)) drop-shadow(0 0 12px ${glowColor})`
                      : 'drop-shadow(4px 4px 8px rgb(163 177 198 / 0.5)) drop-shadow(-4px -4px 8px rgba(255,255,255,0.45))',
                  }}
                />

                {/* Monitor */}
                <rect
                  x={agent.monitor.x - 36}
                  y={agent.monitor.y - 28}
                  width={72}
                  height={44}
                  rx="6"
                  fill={active || done ? agent.colorLight : 'rgb(163 177 198 / 0.12)'}
                  stroke={active || done ? agent.color : 'rgb(163 177 198 / 0.3)'}
                  strokeWidth="1.5"
                />
                {/* Monitor stand */}
                <rect
                  x={agent.monitor.x - 4}
                  y={agent.monitor.y + 16}
                  width={8}
                  height={10}
                  rx="2"
                  fill="rgb(163 177 198 / 0.4)"
                />

                {/* Monitor screen content */}
                {(active || done) && (
                  <>
                    <rect x={agent.monitor.x - 28} y={agent.monitor.y - 20} width={56} height={4} rx="2"
                      fill={agent.color} opacity="0.7" />
                    <rect x={agent.monitor.x - 28} y={agent.monitor.y - 12} width={tick % 3 === 0 ? 40 : tick % 3 === 1 ? 34 : 48}
                      height={3} rx="1.5" fill={agent.color} opacity="0.4" />
                    <rect x={agent.monitor.x - 28} y={agent.monitor.y - 5} width={tick % 2 === 0 ? 30 : 44}
                      height={3} rx="1.5" fill={agent.color} opacity="0.3" />
                    <rect x={agent.monitor.x - 28} y={agent.monitor.y + 2} width={20}
                      height={3} rx="1.5" fill={agent.color} opacity="0.2" />
                  </>
                )}

                {/* Agent avatar circle */}
                <circle
                  cx={agent.desk.x}
                  cy={agent.desk.y + 32}
                  r={22}
                  fill={agent.color}
                  style={{
                    filter: active
                      ? `drop-shadow(0 0 ${tick % 2 === 0 ? 8 : 14}px ${agent.color})`
                      : done
                        ? `drop-shadow(0 0 6px var(--success))`
                        : 'none',
                  }}
                />
                <text
                  x={agent.desk.x}
                  y={agent.desk.y + 38}
                  textAnchor="middle"
                  fill="white"
                  fontSize="14"
                  fontWeight="800"
                  fontFamily="'Plus Jakarta Sans', sans-serif"
                >
                  {agent.initial}
                </text>

                {/* Name label */}
                <text
                  x={agent.desk.x}
                  y={agent.desk.y + 78}
                  textAnchor="middle"
                  fill="var(--fg)"
                  fontSize="11"
                  fontWeight="700"
                  fontFamily="'Plus Jakarta Sans', sans-serif"
                >
                  {agent.name}
                </text>
                <text
                  x={agent.desk.x}
                  y={agent.desk.y + 91}
                  textAnchor="middle"
                  fill="var(--muted)"
                  fontSize="9"
                  fontWeight="600"
                  letterSpacing="0.5"
                  fontFamily="'DM Sans', sans-serif"
                  textDecoration=""
                >
                  {agent.role.toUpperCase()}
                </text>

                {/* Progress bar */}
                {(active || done) && (
                  <>
                    <rect
                      x={agent.desk.x - 55}
                      y={agent.desk.y + 100}
                      width={110}
                      height={8}
                      rx="4"
                      fill="rgb(163 177 198 / 0.25)"
                    />
                    <rect
                      x={agent.desk.x - 55}
                      y={agent.desk.y + 100}
                      width={110 * (pct / 100)}
                      height={8}
                      rx="4"
                      fill={done ? 'var(--success)' : agent.color}
                    />
                  </>
                )}

                {/* Speech bubble */}
                {(active || done) && (
                  <g>
                    {/* Bubble background */}
                    <rect
                      x={agent.bubble.x - 100}
                      y={agent.bubble.y - 24}
                      width={200}
                      height={36}
                      rx="10"
                      fill="var(--bg)"
                      style={{ filter: 'drop-shadow(3px 3px 6px rgb(163 177 198 / 0.5)) drop-shadow(-3px -3px 6px rgba(255,255,255,0.45))' }}
                    />
                    {/* Bubble tail */}
                    <polygon
                      points={`${agent.bubble.x - 10},${agent.bubble.y + 12} ${agent.bubble.x + 10},${agent.bubble.y + 12} ${agent.bubble.x},${agent.bubble.y + 24}`}
                      fill="var(--bg)"
                    />
                    {/* Bubble text */}
                    <text
                      x={agent.bubble.x}
                      y={agent.bubble.y - 1}
                      textAnchor="middle"
                      fill="var(--fg)"
                      fontSize="9.5"
                      fontWeight="600"
                      fontFamily="'DM Sans', sans-serif"
                    >
                      {label.length > 28 ? label.slice(0, 28) + '…' : label}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* Bottom: recent events ticker */}
          <rect x="20" y="368" width="940" height="36" rx="10"
            fill="var(--bg)"
            style={{ filter: 'drop-shadow(2px 2px 5px rgb(163 177 198 / 0.5)) drop-shadow(-2px -2px 5px rgba(255,255,255,0.45))' }} />
          <text x="36" y="391" fill="var(--muted)" fontSize="8.5" fontWeight="700" letterSpacing="0.5">
            LIVE
          </text>
          <circle cx="55" cy="386" r="4" fill="var(--success)">
            <animate attributeName="opacity" values="1;0.3;1" dur="1.5s" repeatCount="indefinite" />
          </circle>
          {recentEvents.slice(0, 4).map((e, i) => (
            <text key={i} x={75 + i * 225} y="391" fill="var(--fg)" fontSize="8.5" fontWeight="500">
              <tspan fill="var(--muted)">{e.stage} · </tspan>{e.action?.replace(/_/g, ' ')}
            </text>
          ))}
        </svg>
      </div>

      {/* Side panel: agent status cards */}
      <div className="office-sidebar">
        <div className="office-sidebar-title">Agent Status</div>
        {AGENTS.map(agent => {
          const state = prog[agent.key as keyof typeof prog];
          const active = isActive(state);
          const done = isDone(state);
          const pct = state?.progress || 0;
          return (
            <div
              key={agent.key}
              className={`office-agent-card ${active ? 'active' : ''} ${done ? 'done' : ''}`}
              style={{ '--agent-color': agent.color } as any}
            >
              <div className="office-agent-icon" style={{ background: agent.color }}>{agent.initial}</div>
              <div className="office-agent-info">
                <div className="office-agent-name">{agent.name}</div>
                <div className="office-agent-role">{agent.role}</div>
                <div className="office-agent-status">{stateLabel(agent, state)}</div>
                {(active || done) && (
                  <div className="office-agent-bar">
                    <div className="office-agent-fill" style={{
                      width: `${pct}%`,
                      background: done ? 'var(--success)' : agent.color,
                    }} />
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {/* Stats */}
        <div className="office-stats">
          <div className="office-stat">
            <div className="office-stat-label">Events</div>
            <div className="office-stat-value">{events.length}</div>
          </div>
          <div className="office-stat">
            <div className="office-stat-label">Revenue</div>
            <div className="office-stat-value success">${pnl?.earned?.toLocaleString() || 0}</div>
          </div>
          <div className="office-stat">
            <div className="office-stat-label">Net</div>
            <div className="office-stat-value success">${pnl?.net?.toLocaleString() || 0}</div>
          </div>
        </div>
      </div>
      </div>{/* end office-body */}
    </div>
  );
}
