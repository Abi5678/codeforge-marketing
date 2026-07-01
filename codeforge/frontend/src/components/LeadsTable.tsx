import React, { useState, useMemo } from 'react';

const STAGE_COLORS: Record<string, string> = {
  PROSPECT: '#6b7280',
  ANALYZE: '#6b7280',
  OUTREACH: '#3b82f6',
  CONVERSE: '#eab308',
  NEGOTIATE: '#f97316',
  CLOSED_WON: '#10b981',
  CLOSED_LOST: '#ef4444',
  EVENT: '#6b7280',
};

interface Lead {
  lead_id: string;
  company: string;
  domain: string;
  email: string;
  contact_name: string;
  contact_title: string;
  description: string;
  industry: string;
  team_size: number;
  tech_stack: string[];
  pain_points: string[];
  source: string;
  source_url: string;
  stage: string;
}

interface LeadsTableProps {
  leads: Lead[];
  events?: any[];
  selectedLead?: string | null;
  onSelectLead?: (id: string) => void;
}

function getLeadStage(leadId: string, events: any[]): string {
  const leadEvents = events.filter(e => e.lead_id === leadId);
  if (leadEvents.length === 0) return 'PROSPECT';
  return leadEvents[0]?.stage || 'PROSPECT';
}

export default function LeadsTable({ leads, events = [], selectedLead, onSelectLead }: LeadsTableProps) {
  const [sortConfig, setSortConfig] = useState<{ key: keyof Lead; direction: 'asc' | 'desc' } | null>(null);

  const requestSort = (key: keyof Lead) => {
    let direction: 'asc' | 'desc' = 'asc';
    if (sortConfig && sortConfig.key === key && sortConfig.direction === 'asc') {
      direction = 'desc';
    }
    setSortConfig({ key, direction });
  };

  const sortedLeads = useMemo(() => {
    if (!sortConfig) return leads;
    return [...leads].sort((a, b) => {
      if (a[sortConfig.key] < b[sortConfig.key]) return sortConfig.direction === 'asc' ? -1 : 1;
      if (a[sortConfig.key] > b[sortConfig.key]) return sortConfig.direction === 'asc' ? 1 : -1;
      return 0;
    });
  }, [leads, sortConfig]);

  if (leads.length === 0) {
    return <div className="empty-state">No leads found</div>;
  }

  return (
    <div className="leads-table">
      <table>
        <thead>
          <tr>
            <th onClick={() => requestSort('company')}>Company</th>
            <th>Stage</th>
            <th onClick={() => requestSort('email')}>Email</th>
            <th onClick={() => requestSort('source')}>Source</th>
          </tr>
        </thead>
        <tbody>
          {sortedLeads.map(lead => {
            const stage = getLeadStage(lead.lead_id, events);
            const isSelected = selectedLead === lead.lead_id;
            return (
              <tr
                key={lead.lead_id}
                className={isSelected ? 'selected' : ''}
                onClick={() => onSelectLead?.(lead.lead_id)}
                style={{ cursor: onSelectLead ? 'pointer' : 'default' }}
              >
                <td>{lead.company || lead.lead_id}</td>
                <td>
                  <span className="stage-badge" style={{ background: STAGE_COLORS[stage] || '#6b7280' }}>
                    {stage}
                  </span>
                </td>
                <td className="text-muted">{lead.email}</td>
                <td className="text-muted">{lead.source}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
