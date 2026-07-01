import React, { useState } from 'react';
import AgentActivity from './AgentActivity';
import ReplyModal from './ReplyModal';

interface LeadDetailProps {
  leadId: string;
  leadData: any;
  conversations: any[];
  deals: any[];
  agentProgress: any;
  onClose: () => void;
  onRefresh: () => void;
  apiUrl: string;
}

const STAGE_COLORS: Record<string, string> = {
  PROSPECT: '#6b7280',
  ANALYZE: '#6b7280',
  OUTREACH: '#3b82f6',
  CONVERSE: '#eab308',
  NEGOTIATE: '#f97316',
  CLOSED_WON: '#10b981',
  CLOSED_LOST: '#ef4444',
};

export default function LeadDetail({
  leadId, leadData, conversations, deals, agentProgress,
  onClose, onRefresh, apiUrl,
}: LeadDetailProps) {
  const [tab, setTab] = useState<'overview' | 'conversation' | 'deal' | 'emails'>('overview');
  const [showReply, setShowReply] = useState(false);
  const [actionLoading, setActionLoading] = useState('');
  const [closePrice, setClosePrice] = useState('');
  const [showCloseForm, setShowCloseForm] = useState(false);

  const lead = leadData?.lead || {};
  const stage = leadData?.stage || 'PROSPECT';
  const analysis = leadData?.analysis || {};
  const leadConvos = conversations.filter(c => c.lead_id === leadId);
  const leadDeals = deals.filter(d => d.lead_id === leadId);
  const outboundEmails = leadConvos.filter(c => c.direction === 'outbound');

  const showAgents = agentProgress?.oracle?.state !== 'idle' &&
                     agentProgress?.oracle?.state !== 'error' &&
                     agentProgress?.oracle?.state !== '';

  const apiCall = async (path: string, body?: any) => {
    const res = await fetch(`${apiUrl}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    });
    const d = await res.json();
    if (d.error) throw new Error(d.error);
    return d;
  };

  const handleOutreach = async () => {
    setActionLoading('outreach');
    try {
      await apiCall(`/api/leads/${leadId}/outreach`);
      onRefresh();
    } catch (e: any) {
      alert(e.message);
    } finally {
      setActionLoading('');
    }
  };

  const handleClose = async (outcome: 'won' | 'lost') => {
    const price = parseFloat(closePrice) || analysis.estimated_price_usd || 18500;
    setActionLoading('close');
    try {
      await apiCall(`/api/leads/${leadId}/close`, { outcome, price_usd: price });
      setShowCloseForm(false);
      onRefresh();
    } catch (e: any) {
      alert(e.message);
    } finally {
      setActionLoading('');
    }
  };

  const handleBuild = async () => {
    setActionLoading('build');
    try {
      const deal = leadDeals[0];
      const price = deal?.price_usd || deal?.deal?.price_usd || analysis.estimated_price_usd || 18500;
      await apiCall(`/api/leads/${leadId}/build`, { price_usd: price });
      onRefresh();
    } catch (e: any) {
      alert(e.message);
    } finally {
      setActionLoading('');
    }
  };

  const isBuilding = agentProgress?.oracle?.state === 'scoring' ||
                     agentProgress?.vulcan?.state === 'generating' ||
                     agentProgress?.vulcan?.state === 'testing' ||
                     agentProgress?.aegis?.state === 'scanning';

  return (
    <>
      <div className="lead-detail">
        <div className="lead-detail-header">
          <div>
            <h2>{lead.company || leadId}</h2>
            <span className="stage-badge" style={{ background: STAGE_COLORS[stage] || '#6b7280' }}>
              {stage}
            </span>
          </div>
          <button className="lead-detail-close" onClick={onClose}>×</button>
        </div>

        <div className="lead-detail-tabs">
          {(['overview', 'conversation', 'deal', 'emails'] as const).map(t => (
            <button
              key={t}
              className={`tab-btn ${tab === t ? 'active' : ''}`}
              onClick={() => setTab(t)}
            >
              {t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>

        <div className="lead-detail-content">
          {tab === 'overview' && (
            <div className="tab-overview">
              <div className="detail-row"><span>Contact</span><span>{lead.contact_name} ({lead.contact_title})</span></div>
              <div className="detail-row"><span>Email</span><span>{lead.email}</span></div>
              <div className="detail-row"><span>Industry</span><span>{lead.industry}</span></div>
              <div className="detail-row"><span>Team Size</span><span>{lead.team_size}</span></div>
              <div className="detail-row"><span>Stage</span><span>{lead.stage}</span></div>
              {analysis.lead_score && (
                <div className="detail-row"><span>Lead Score</span><span className="score-badge">{analysis.lead_score}</span></div>
              )}
              {analysis.recommended_tier && (
                <div className="detail-row"><span>Recommended</span><span>{analysis.recommended_tier}</span></div>
              )}
              {analysis.estimated_price_usd && (
                <div className="detail-row"><span>Est. Price</span><span>${analysis.estimated_price_usd?.toLocaleString()}</span></div>
              )}
              {analysis.gaps && analysis.gaps.length > 0 && (
                <div className="detail-section">
                  <h4>Identified Gaps</h4>
                  <ul>{analysis.gaps.map((g: string, i: number) => <li key={i}>{g}</li>)}</ul>
                </div>
              )}
              {lead.description && (
                <div className="detail-section">
                  <h4>Description</h4>
                  <p>{lead.description}</p>
                </div>
              )}
            </div>
          )}

          {tab === 'conversation' && (
            <div className="tab-conversation">
              {leadConvos.length === 0 ? (
                <div className="empty-state">No messages yet</div>
              ) : (
                <div className="chat-thread">
                  {leadConvos.map((msg, i) => (
                    <div key={i} className={`chat-bubble ${msg.direction === 'outbound' ? 'outbound' : 'inbound'}`}>
                      <div className="chat-bubble-header">
                        <span className="chat-role">{msg.direction === 'outbound' ? 'Agent' : 'Client'}</span>
                        <span className="chat-time">{new Date(msg.ts).toLocaleTimeString()}</span>
                      </div>
                      <div className="chat-body">{msg.message}</div>
                      {msg.intent && (
                        <span className={`intent-badge intent-${msg.intent}`}>{msg.intent}</span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {tab === 'deal' && (
            <div className="tab-deal">
              {leadDeals.length === 0 ? (
                <div className="empty-state">No deals yet</div>
              ) : (
                leadDeals.map((d, i) => {
                  const deal = d.deal || {};
                  const price = deal.price_usd || d.price_usd || 0;
                  const advancePaid = d.advance?.status === 'paid';
                  const finalPaid = d.final?.status === 'paid';
                  const pct = advancePaid && finalPaid ? 100 : advancePaid ? 30 : 0;
                  return (
                    <div key={i} className="deal-card">
                      <div className="detail-row"><span>Scope</span><span>{deal.scope || d.scope || 'TBD'}</span></div>
                      <div className="detail-row"><span>Price</span><span>${price.toLocaleString()}</span></div>
                      <div className="deal-progress">
                        <div className="deal-progress-label">Payment: {pct}%</div>
                        <div className="deal-progress-bar">
                          <div className="deal-progress-fill" style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                      {d.advance && (
                        <div className="invoice-card">
                          <span>Advance (30%)</span>
                          <span>${(price * 0.3).toLocaleString()}</span>
                          <span className={`status-pill ${d.advance.status}`}>{d.advance.status}</span>
                        </div>
                      )}
                      {d.final && (
                        <div className="invoice-card">
                          <span>Final (70%)</span>
                          <span>${(price * 0.7).toLocaleString()}</span>
                          <span className={`status-pill ${d.final.status}`}>{d.final.status}</span>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
              {showAgents && agentProgress && (
                <AgentActivity progress={agentProgress} />
              )}
            </div>
          )}

          {tab === 'emails' && (
            <div className="tab-emails">
              {outboundEmails.length === 0 ? (
                <div className="empty-state">No emails sent</div>
              ) : (
                outboundEmails.map((email, i) => (
                  <div key={i} className="email-card">
                    <div className="email-card-header">
                      <span className={`intent-badge intent-${email.intent}`}>{email.intent}</span>
                      <span className="email-time">{new Date(email.ts).toLocaleString()}</span>
                    </div>
                    <div className="email-body">{email.message}</div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>

        {/* ── Stage-gated action buttons ── */}
        <div className="lead-actions">
          {stage === 'PROSPECT' || stage === 'ANALYZE' ? (
            <button className="btn-primary" onClick={handleOutreach}
              disabled={actionLoading === 'outreach'}>
              {actionLoading === 'outreach' ? 'Sending…' : '▶ Send Outreach'}
            </button>
          ) : null}

          {(stage === 'OUTREACH' || stage === 'CONVERSE') && (
            <button className="btn-primary" onClick={() => { setShowReply(true); setTab('conversation'); }}>
              {stage === 'OUTREACH' ? '📨 Log Reply' : '✍ Draft Reply'}
            </button>
          )}

          {(stage === 'CONVERSE' || stage === 'NEGOTIATE') && !showCloseForm && (
            <button className="btn-ghost" onClick={() => setShowCloseForm(true)}>
              Close Deal
            </button>
          )}

          {showCloseForm && (
            <div className="close-deal-form">
              <input
                className="form-input price-input"
                type="number"
                placeholder={`Price (est. $${analysis.estimated_price_usd?.toLocaleString() || '18,500'})`}
                value={closePrice}
                onChange={e => setClosePrice(e.target.value)}
              />
              <button className="btn-success" onClick={() => handleClose('won')}
                disabled={actionLoading === 'close'}>
                {actionLoading === 'close' ? '…' : '✅ Won'}
              </button>
              <button className="btn-danger" onClick={() => handleClose('lost')}
                disabled={actionLoading === 'close'}>
                {actionLoading === 'close' ? '…' : '❌ Lost'}
              </button>
              <button className="btn-ghost" onClick={() => setShowCloseForm(false)}>Cancel</button>
            </div>
          )}

          {stage === 'CLOSED_WON' && !isBuilding && (
            <button className="btn-primary" onClick={handleBuild}
              disabled={actionLoading === 'build'}>
              {actionLoading === 'build' ? 'Starting…' : '🏗 Start Build'}
            </button>
          )}

          {isBuilding && (
            <span className="building-indicator">🔄 Build in progress…</span>
          )}
        </div>
      </div>

      {showReply && (
        <ReplyModal
          leadId={leadId}
          leadName={lead.company || leadId}
          apiUrl={apiUrl}
          onClose={() => setShowReply(false)}
          onSuccess={() => { onRefresh(); setShowReply(false); }}
        />
      )}
    </>
  );
}
