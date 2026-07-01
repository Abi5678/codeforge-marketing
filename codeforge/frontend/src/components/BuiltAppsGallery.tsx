import React from 'react';

interface BuiltApp {
  lead_id: string;
  price_usd: number;
  app_dir: string;
  tests_passed: number;
  ts: string;
}

interface BuiltAppsGalleryProps {
  built: BuiltApp[];
}

export default function BuiltAppsGallery({ built }: BuiltAppsGalleryProps) {
  const [selectedApp, setSelectedApp] = React.useState<BuiltApp | null>(null);

  if (built.length === 0) {
    return (
      <div className="gallery">
        <h3>No builds yet</h3>
        <p>The agency hasn't built any applications yet.</p>
      </div>
    );
  }

  return (
    <div className="gallery">
      <div className="grid">
        {built.map(app => (
          <div
            key={app.ts}
            className="card app-card"
            onClick={() => setSelectedApp(app)}
          >
            <div className="app-header">
              <div className="app-id">{app.lead_id}</div>
              <div className="app-price">${app.price_usd}</div>
            </div>
            <div className="app-body">
              <div className="app-meta">
                <span>✅ {app.tests_passed} tests passed</span>
                <span>📁 {app.app_dir.split('/').pop()}</span>
              </div>
              <div className="app-time">
                {/* relative time */}
                <span>{new Date(app.ts).toLocaleTimeString()}</span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Modal */}
      {selectedApp && (
        <div className="modal-backdrop" onClick={(e) => { if (e.target === e.currentTarget) setSelectedApp(null); }}>
          <div className="modal-content">
            <h3>Build Details</h3>
            <pre className="json-viewer">{JSON.stringify(selectedApp, null, 2)}</pre>
            <button className="button-outline" onClick={() => setSelectedApp(null)}>
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}