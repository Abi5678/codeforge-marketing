import React from 'react';

const STAGES = [
  { key: 'PROSPECT', label: 'Prospect', color: '#6b7280' },
  { key: 'OUTREACH', label: 'Outreach', color: '#3b82f6' },
  { key: 'CONVERSE', label: 'Converse', color: '#eab308' },
  { key: 'NEGOTIATE', label: 'Negotiate', color: '#f97316' },
  { key: 'CLOSED_WON', label: 'Won', color: '#10b981' },
  { key: 'CLOSED_LOST', label: 'Lost', color: '#ef4444' },
];

interface PipelineBoardProps {
  leads: any[];
  events: any[];
  selectedLead: string | null;
  onSelectLead: (id: string) => void;
}

function getLeadStage(leadId: string, events: any[]): string {
  const leadEvents = events.filter(e => e.lead_id === leadId);
  if (leadEvents.length === 0) return 'PROSPECT';
  return leadEvents[0]?.stage || 'PROSPECT';
}

export default function PipelineBoard({ leads, events, selectedLead, onSelectLead }: PipelineBoardProps) {
  const grouped: Record<string, any[]> = {};
  for (const s of STAGES) grouped[s.key] = [];

  for (const lead of leads) {
    const stage = getLeadStage(lead.lead_id, events);
    if (grouped[stage]) {
      grouped[stage].push(lead);
    } else {
      grouped['PROSPECT'].push(lead);
    }
  }

  return (
    <div className="pipeline-board">
      <h2>Pipeline</h2>
      <div className="pipeline-columns">
        {STAGES.map(stage => (
          <div key={stage.key} className="pipeline-col">
            <div className="pipeline-col-header" style={{ borderBottomColor: stage.color }}>
              <span className="pipeline-stage-dot" style={{ background: stage.color }} />
              {stage.label}
              <span className="pipeline-count">{grouped[stage.key].length}</span>
            </div>
            <div className="pipeline-cards">
              {grouped[stage.key].map(lead => (
                <div
                  key={lead.lead_id}
                  className={`pipeline-card ${selectedLead === lead.lead_id ? 'selected' : ''}`}
                  onClick={() => onSelectLead(lead.lead_id)}
                >
                  <div className="pipeline-card-name">{lead.company || lead.lead_id}</div>
                  {lead.contact_name && (
                    <div className="pipeline-card-contact">{lead.contact_name}</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
