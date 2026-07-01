import React from 'react';

interface ActiveJobsProps {
  pnl: any;
  events: any[];
  agentProgress: any;
}

export default function ActiveJobs({ pnl, events, agentProgress }: ActiveJobsProps) {
  const mode = pnl?.mode || 'mock';
  const earned = pnl?.earned || 0;
  const lastEvent = events[0];
  const lastTime = lastEvent?.ts ? new Date(lastEvent.ts).toLocaleTimeString() : '--';

  let activePhase = '';
  if (agentProgress) {
    if (agentProgress.aegis?.state !== 'idle') activePhase = 'QA';
    else if (agentProgress.vulcan?.state !== 'idle') activePhase = 'BUILD';
    else if (agentProgress.oracle?.state !== 'idle') activePhase = 'SCOPE';
  }

  const builtCount = events.filter(e => e.action === 'built').length;

  return (
    <div className="active-jobs-bar">
      <span>{builtCount} built</span>
      {activePhase && <span className="active-phase">{activePhase}</span>}
      <span>Revenue: ${earned.toLocaleString()}</span>
      <span>Last: {lastTime}</span>
      <span className={`mode-indicator mode-${mode}`}>{mode.toUpperCase()}</span>
    </div>
  );
}
