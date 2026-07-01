interface FunnelData {
  prospected: number;
  contacted: number;
  replied: number;
  won: number;
  built: number;
  conversion: {
    prospected_to_contacted: number;
    contacted_to_replied: number;
    replied_to_won: number;
    won_to_built: number;
  };
}

const FILL_COLORS = ['#6C63FF', '#8B84FF', '#D97706', '#38B2AC', '#06b6d4'];

export default function FunnelVisualization({ data }: { data: FunnelData }) {
  const steps = [
    { label: 'Prospected', value: data.prospected },
    { label: 'Contacted',  value: data.contacted },
    { label: 'Replied',    value: data.replied },
    { label: 'Won',        value: data.won },
    { label: 'Built',      value: data.built },
  ];
  const max = Math.max(...steps.map(s => s.value), 1);

  return (
    <div className="funnel">
      <div className="section-header">
        <h2>Sales Funnel</h2>
      </div>
      <div className="funnel-steps">
        {steps.map((step, i) => {
          const pct = Math.max((step.value / max) * 100, 2);
          return (
            <div key={step.label} className="funnel-step">
              <div className="funnel-step-meta">
                <span className="funnel-step-label">{step.label}</span>
                <span className="funnel-step-value">{step.value}</span>
              </div>
              <div className="funnel-track">
                <div
                  className="funnel-fill"
                  style={{ width: `${pct}%`, background: FILL_COLORS[i] }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
