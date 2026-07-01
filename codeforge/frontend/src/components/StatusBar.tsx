interface StatusBarProps {
  apiOk: boolean;
  lastUpdated: string;
  mode: string;
}

export default function StatusBar({ apiOk, lastUpdated, mode }: StatusBarProps) {
  return (
    <div className="status-bar">
      <span className={`status-dot ${apiOk ? 'ok' : 'err'}`} />
      <span>API: {apiOk ? 'OK' : 'Down'}</span>
      <span>{mode.toUpperCase()}</span>
      <span>{lastUpdated}</span>
    </div>
  );
}
