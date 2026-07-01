interface PNLData {
  earned: number;
  spent: number;
  net: number;
  mode: string;
}

export default function PNLPanel({ data, dealsWon = 0 }: { data: PNLData; dealsWon?: number }) {
  const fmt = (n: number) => `$${Math.abs(n).toLocaleString()}`;

  return (
    <div className="pnl-panel">
      <div className="section-header">
        <h2>Profit &amp; Loss</h2>
        <span className={`mode-pill mode-${data.mode}`}>{data.mode?.toUpperCase()}</span>
      </div>
      <div className="pnl-metrics">
        <div className="pnl-metric">
          <div className="pnl-metric-label">Earned</div>
          <div className="pnl-metric-value success">+{fmt(data.earned)}</div>
        </div>
        <div className="pnl-metric">
          <div className="pnl-metric-label">Spent</div>
          <div className="pnl-metric-value warning">-{fmt(data.spent)}</div>
        </div>
        <div className="pnl-metric">
          <div className="pnl-metric-label">Net</div>
          <div className={`pnl-metric-value ${data.net >= 0 ? 'success' : 'error'}`}>
            {data.net >= 0 ? '+' : '-'}{fmt(data.net)}
          </div>
        </div>
        <div className="pnl-metric">
          <div className="pnl-metric-label">Deals Won</div>
          <div className="pnl-metric-value">{dealsWon}</div>
        </div>
      </div>
    </div>
  );
}
