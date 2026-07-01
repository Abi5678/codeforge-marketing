import React, { useState } from 'react';

interface AddLeadModalProps {
  onClose: () => void;
  onSuccess: () => void;
  apiUrl: string;
}

export default function AddLeadModal({ onClose, onSuccess, apiUrl }: AddLeadModalProps) {
  const [form, setForm] = useState({
    company: '', email: '', website: '', industry: 'SaaS',
    description: '', source: 'cold',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [k]: e.target.value }));

  const submit = async () => {
    if (!form.company.trim() || !form.email.trim()) {
      setError('Company and email are required');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${apiUrl}/api/leads`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });
      const d = await res.json();
      if (d.error) throw new Error(d.error);
      onSuccess();
      onClose();
    } catch (e: any) {
      setError(e.message || 'Failed to add lead');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-box" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h3>Add Lead</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>

        <div className="modal-body">
          <div className="form-row">
            <label>Company *</label>
            <input className="form-input" value={form.company} onChange={set('company')}
              placeholder="Acme Inc." />
          </div>
          <div className="form-row">
            <label>Email *</label>
            <input className="form-input" type="email" value={form.email} onChange={set('email')}
              placeholder="founder@acme.com" />
          </div>
          <div className="form-row">
            <label>Industry</label>
            <select className="form-input" value={form.industry} onChange={set('industry')}>
              {['SaaS', 'HealthTech', 'FinTech', 'EdTech', 'E-commerce', 'Marketplace', 'Other']
                .map(i => <option key={i}>{i}</option>)}
            </select>
          </div>
          <div className="form-row">
            <label>Website</label>
            <input className="form-input" value={form.website} onChange={set('website')}
              placeholder="https://acme.com" />
          </div>
          <div className="form-row">
            <label>Source</label>
            <select className="form-input" value={form.source} onChange={set('source')}>
              <option value="cold">Cold</option>
              <option value="referral">Referral</option>
              <option value="inbound">Inbound</option>
            </select>
          </div>
          <div className="form-row">
            <label>Description</label>
            <textarea className="form-input" rows={3} value={form.description}
              onChange={set('description')} placeholder="Brief description of the company..." />
          </div>
          {error && <div className="form-error">{error}</div>}
        </div>

        <div className="modal-footer">
          <button className="btn-ghost" onClick={onClose} disabled={loading}>Cancel</button>
          <button className="btn-primary" onClick={submit} disabled={loading}>
            {loading ? 'Analyzing…' : '+ Add Lead'}
          </button>
        </div>
      </div>
    </div>
  );
}
