import React, { useState } from 'react';

interface ReplyModalProps {
  leadId: string;
  leadName: string;
  apiUrl: string;
  onClose: () => void;
  onSuccess: () => void;
}

type Step = 'paste' | 'draft' | 'sending';

export default function ReplyModal({ leadId, leadName, apiUrl, onClose, onSuccess }: ReplyModalProps) {
  const [step, setStep] = useState<Step>('paste');
  const [inbound, setInbound] = useState('');
  const [intent, setIntent] = useState('');
  const [confidence, setConfidence] = useState(0);
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const classify = async () => {
    if (!inbound.trim()) { setError('Paste the inbound email first'); return; }
    setLoading(true); setError('');
    try {
      const res = await fetch(`${apiUrl}/api/leads/${leadId}/process-reply`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: inbound }),
      });
      const d = await res.json();
      if (d.error) throw new Error(d.error);
      setIntent(d.intent || 'interested');
      setConfidence(d.confidence || 0.8);
      setDraft(d.draft_reply || '');
      setStep('draft');
    } catch (e: any) {
      setError(e.message || 'Failed to process reply');
    } finally {
      setLoading(false);
    }
  };

  const send = async () => {
    if (!draft.trim()) { setError('Reply text cannot be empty'); return; }
    setStep('sending'); setError('');
    try {
      const res = await fetch(`${apiUrl}/api/leads/${leadId}/send-reply`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ inbound_text: inbound, reply_text: draft, intent }),
      });
      const d = await res.json();
      if (d.error) throw new Error(d.error);
      onSuccess();
      onClose();
    } catch (e: any) {
      setError(e.message || 'Failed to send reply');
      setStep('draft');
    }
  };

  const INTENT_COLORS: Record<string, string> = {
    interested: '#10b981', objection: '#f97316', not_now: '#6b7280',
    unsubscribe: '#ef4444', other: '#8b5cf6',
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-box modal-wide" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{step === 'paste' ? 'Log Inbound Reply' : 'Review & Send Reply'}</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>

        <div className="modal-body">
          {step === 'paste' && (
            <>
              <p className="modal-hint">Paste the email you received from <strong>{leadName}</strong>:</p>
              <textarea
                className="form-input reply-paste"
                rows={8}
                value={inbound}
                onChange={e => setInbound(e.target.value)}
                placeholder="Paste inbound email text here…"
              />
            </>
          )}

          {(step === 'draft' || step === 'sending') && (
            <>
              <div className="reply-intent-row">
                <span className="reply-intent-label">Intent detected:</span>
                <span className="intent-badge"
                  style={{ background: INTENT_COLORS[intent] || '#8b5cf6', color: '#fff', padding: '2px 10px', borderRadius: 999, fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase' }}>
                  {intent}
                </span>
                <span className="reply-confidence">{Math.round(confidence * 100)}% confidence</span>
              </div>
              <div className="reply-section-label">Inbound (from client)</div>
              <div className="reply-inbound-preview">{inbound}</div>
              <div className="reply-section-label">AI-drafted reply (editable)</div>
              <textarea
                className="form-input reply-draft"
                rows={8}
                value={draft}
                onChange={e => setDraft(e.target.value)}
              />
            </>
          )}

          {error && <div className="form-error">{error}</div>}
        </div>

        <div className="modal-footer">
          <button className="btn-ghost" onClick={onClose} disabled={loading || step === 'sending'}>
            Cancel
          </button>
          {step === 'paste' && (
            <button className="btn-primary" onClick={classify} disabled={loading}>
              {loading ? 'Classifying…' : 'Classify & Draft →'}
            </button>
          )}
          {(step === 'draft' || step === 'sending') && (
            <>
              <button className="btn-ghost" onClick={() => setStep('paste')} disabled={step === 'sending'}>
                ← Back
              </button>
              <button className="btn-primary" onClick={send} disabled={step === 'sending'}>
                {step === 'sending' ? 'Sending…' : '✉ Send Reply'}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
