import React, { useEffect, useState, lazy, Suspense } from 'react';
import StatusBar from './components/StatusBar';
import FunnelVisualization from './components/FunnelVisualization';
import PNLPanel from './components/PNLPanel';
import EventsFeed from './components/EventsFeed';
import LeadsTable from './components/LeadsTable';
import BuiltAppsGallery from './components/BuiltAppsGallery';
import ThemeToggle from './components/ThemeToggle';
import PipelineBoard from './components/PipelineBoard';
import LeadDetail from './components/LeadDetail';
import ActiveJobs from './components/ActiveJobs';
import AddLeadModal from './components/AddLeadModal';
import OpsView from './components/OpsView';
const DelegationOffice = React.lazy(() => import('./components/DelegationOffice'));

type View = 'dashboard' | 'ops' | 'office';

function App() {
  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

  const [data, setData] = useState({
    funnel: null as any,
    pnl: null as any,
    events: [] as any[],
    leads: [] as any[],
    built: [] as any[],
    conversations: [] as any[],
    deals: [] as any[],
    agentProgress: null as any,
  });
  const [selectedLead, setSelectedLead] = useState<string | null>(null);
  const [leadDetail, setLeadDetail] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<View>('dashboard');
  const [theme, setTheme] = useState<'light' | 'dark'>(
    (localStorage.getItem('theme') as 'light' | 'dark') || 'light'
  );
  const [showAddLead, setShowAddLead] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [prospecting, setProspecting] = useState(false);

  const fetchData = async () => {
    try {
      setError(null);
      const [funnelRes, pnlRes, eventsRes, leadsRes, builtRes, convosRes, dealsRes, progressRes] =
        await Promise.all([
          fetch(`${API_URL}/api/funnel`),
          fetch(`${API_URL}/api/pnl`),
          fetch(`${API_URL}/api/events?limit=30`),
          fetch(`${API_URL}/api/leads`),
          fetch(`${API_URL}/api/built`),
          fetch(`${API_URL}/api/conversations`),
          fetch(`${API_URL}/api/deals`),
          fetch(`${API_URL}/api/agent-progress`),
        ]);

      const results = await Promise.all([
        funnelRes.ok ? funnelRes.json() : null,
        pnlRes.ok ? pnlRes.json() : null,
        eventsRes.ok ? eventsRes.json() : [],
        leadsRes.ok ? leadsRes.json() : [],
        builtRes.ok ? builtRes.json() : [],
        convosRes.ok ? convosRes.json() : [],
        dealsRes.ok ? dealsRes.json() : [],
        progressRes.ok ? progressRes.json() : null,
      ]);

      setData({
        funnel: results[0],
        pnl: results[1],
        events: results[2],
        leads: results[3],
        built: results[4],
        conversations: results[5],
        deals: results[6],
        agentProgress: results[7],
      });
    } catch (err: any) {
      console.error('Failed to fetch data:', err);
      setError(err.message || 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedLead) {
      fetch(`${API_URL}/api/lead/${selectedLead}`)
        .then(r => r.ok ? r.json() : null)
        .then(d => setLeadDetail(d))
        .catch(() => setLeadDetail(null));
    } else {
      setLeadDetail(null);
    }
  }, [selectedLead, data.events.length]);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, [theme]);

  const handleThemeToggle = () => {
    setTheme(prev => (prev === 'light' ? 'dark' : 'light'));
  };

  const handleProspect = async () => {
    const query = prompt('Search query for leads:', 'seed stage startup MVP software development');
    if (!query) return;
    setProspecting(true);
    try {
      await fetch(`${API_URL}/api/prospect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, max_leads: 5 }),
      });
      setTimeout(fetchData, 3000);
    } finally {
      setProspecting(false);
    }
  };

  const handleReset = async () => {
    if (!confirm('Reset all CRM data to fixtures? This clears events, conversations, ledger, and builds.')) return;
    setResetting(true);
    try {
      await fetch(`${API_URL}/api/demo/reset`, { method: 'POST' });
      setSelectedLead(null);
      await fetchData();
    } finally {
      setResetting(false);
    }
  };

  if (loading && !data.funnel) {
    return (
      <div className="app">
        <header className="app-header">
          <h1>Code<span>Forge</span> Agency</h1>
        </header>
        <div className="loading">Loading...</div>
      </div>
    );
  }

  if (error && !data.funnel) {
    return (
      <div className="app">
        <header className="app-header">
          <h1>Code<span>Forge</span> Agency</h1>
        </header>
        <div className="error">
          <p>{error}</p>
          <button onClick={fetchData} className="button-primary">Retry</button>
        </div>
      </div>
    );
  }

  return (
    <div className={`app ${theme}`}>
      <header className="app-header">
        <h1>Code<span>Forge</span> Agency</h1>
        <div className="header-center">
          <button className={`view-btn ${view === 'dashboard' ? 'active' : ''}`} onClick={() => setView('dashboard')}>
            Dashboard
          </button>
          <button className={`view-btn ${view === 'ops' ? 'active' : ''}`} onClick={() => setView('ops')}>
            Ops
          </button>
          <button className={`view-btn ${view === 'office' ? 'active' : ''}`} onClick={() => setView('office')}>
            Office
          </button>
        </div>
        <div className="header-right">
          <button className="btn-header-action" onClick={handleProspect} disabled={prospecting} title="Auto-discover leads via Firecrawl">
            {prospecting ? '🔍…' : '🔍 Find Leads'}
          </button>
          <button className="btn-header-action" onClick={() => setShowAddLead(true)} title="Add new lead">
            + Lead
          </button>
          <button className="btn-header-reset" onClick={handleReset} disabled={resetting} title="Reset demo data">
            {resetting ? '…' : '↺ Reset'}
          </button>
          <StatusBar
            apiOk={true}
            lastUpdated={new Date().toLocaleTimeString()}
            mode={data.pnl?.mode || 'unknown'}
          />
          <ThemeToggle theme={theme} setTheme={handleThemeToggle} />
        </div>
      </header>

      {view === 'dashboard' && (
        <main className={`dashboard-layout ${selectedLead && leadDetail ? 'has-detail' : ''}`}>
          <div className="dashboard-main">
            <section className="card wide">
              {data.funnel && <FunnelVisualization data={data.funnel} />}
            </section>
            <section className="card wide">
              {data.pnl && <PNLPanel data={data.pnl} dealsWon={data.funnel?.won || 0} />}
            </section>
            <section className="card wide">
              <PipelineBoard
                leads={data.leads}
                events={data.events}
                selectedLead={selectedLead}
                onSelectLead={setSelectedLead}
              />
            </section>
            <div className="dashboard-split">
              <section className="card tall">
                <div className="section-header">
                  <h2>Recent Events</h2>
                  <button onClick={fetchData} className="button-outline btn-sm">Refresh</button>
                </div>
                <EventsFeed events={data.events} />
              </section>
              <section className="card tall">
                <div className="section-header"><h2>Leads</h2></div>
                <LeadsTable
                  leads={data.leads}
                  events={data.events}
                  selectedLead={selectedLead}
                  onSelectLead={setSelectedLead}
                />
              </section>
            </div>
            <section className="card wide">
              <BuiltAppsGallery built={data.built} />
            </section>
          </div>

          {selectedLead && leadDetail && (
            <div className="dashboard-detail">
              <LeadDetail
                leadId={selectedLead}
                leadData={leadDetail}
                conversations={data.conversations}
                deals={data.deals}
                agentProgress={data.agentProgress}
                onClose={() => setSelectedLead(null)}
                onRefresh={fetchData}
                apiUrl={API_URL}
              />
            </div>
          )}
        </main>
      )}

      {view === 'ops' && (
        <main style={{ flex: 1, display: 'flex', minHeight: 0, overflow: 'hidden' }}>
          <OpsView apiUrl={API_URL} events={data.events} />
        </main>
      )}

      {view === 'office' && (
        <main style={{ flex: 1, display: 'flex', minHeight: 0, overflow: 'hidden', padding: 0 }}>
          <React.Suspense fallback={<div className="loading">Loading 3D Office…</div>}>
            <DelegationOffice />
          </React.Suspense>
        </main>
      )}

      <ActiveJobs pnl={data.pnl} events={data.events} agentProgress={data.agentProgress} />

      {showAddLead && (
        <AddLeadModal
          onClose={() => setShowAddLead(false)}
          onSuccess={fetchData}
          apiUrl={API_URL}
        />
      )}
    </div>
  );
}

export default App;
