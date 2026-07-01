interface Event {
  ts: string;
  lead_id: string;
  stage: string;
  action: string;
  payload: Record<string, any>;
  mode: string;
}

interface EventsFeedProps {
  events: Event[];
}

export default function EventsFeed({ events }: EventsFeedProps) {
  const timeAgo = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffSeconds = Math.floor((now.getTime() - date.getTime()) / 1000);
    if (diffSeconds < 5) return 'just now';
    if (diffSeconds < 60) return `${diffSeconds}s ago`;
    if (diffSeconds < 3600) return `${Math.floor(diffSeconds / 60)}m ago`;
    if (diffSeconds < 86400) return `${Math.floor(diffSeconds / 3600)}h ago`;
    return `${Math.floor(diffSeconds / 86400)}d ago`;
  };

  const actionIcons: Record<string, string> = {
    outreach: '📧',
    reply: '💬',
    negotiation: '🤝',
    invoice: '💰',
    build: '🏗️',
    test: '🧪',
    deploy: '🚀',
    won: '🏆',
    lost: '❌',
  };

  if (events.length === 0) {
    return <div className="empty-state">No events yet</div>;
  }

  return (
    <div className="events-feed">
      {events.map((event) => (
        <div key={event.ts} className="event-item">
          <div className="event-time">{timeAgo(event.ts)}</div>
          <div className="event-content">
            <div className="event-action">
              {actionIcons[event.action.toLowerCase()] || '⚡'}
              <span>{event.stage} → {event.action}</span>
            </div>
            <div className="event-payload">
              {/* Simple payload display - show first few key/value pairs */}
              {Object.entries(event.payload)
                .slice(0, 3)
                .map(([key, value]) => (
                  <span key={key} className="payload-item">
                    <strong>{key}:</strong> {typeof value === 'object' ? JSON.stringify(value).slice(0, 30) : String(value).length > 20 ? String(value).substring(0, 20) + '...' : String(value)}
                  </span>
                ))}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}