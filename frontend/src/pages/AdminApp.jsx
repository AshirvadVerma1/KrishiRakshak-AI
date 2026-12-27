import { useState } from 'react';
import { IndianRupee, LayoutDashboard, ScrollText, SlidersHorizontal, Users } from 'lucide-react';
import { Route, Routes } from 'react-router-dom';
import { Bars } from '../components/charts';
import Shell from '../components/Shell';
import { DataTable, Empty, ErrorNote, Field, Kpi, Tile } from '../components/ui';
import { useLoad } from '../hooks/useLoad';
import { api } from '../services/api';

const get = (p) => api('admin', `/api/admin${p}`);

function Overview() {
  const { data, error } = useLoad(() => get('/stats'), []);
  if (!data) return <ErrorNote>{error}</ErrorNote>;
  const tot = data.totals;
  const chart = (title, rows) => <Tile className="lg:col-span-6" title={title} table={{ head: ['Name', 'Count'], rows: rows.map((r) => [r.name, r.value]) }}>{rows.length ? <Bars data={rows} x="name" y="value" name="Count" /> : <Empty>No data yet</Empty>}</Tile>;
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-extrabold">Platform overview</h1>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">
        {[['Farmers', tot.farmers], ['Farms', tot.farms], ['Area (acres)', tot.area_acres], ['Soil reports', tot.soil_reports], ['Leaf scans', tot.scans], ['Questions', tot.questions], ['Open alerts', tot.open_alerts]].map(([l, v]) => <Kpi key={l} label={l} value={v} />)}
      </div>
      <div className="grid gap-3 lg:grid-cols-12">{chart('Farms by crop', data.crops)}{chart('Farms by state', data.states)}{chart('Open alerts by type', data.alerts)}{chart('Leaf scan results', data.scans)}</div>
      <section className="tile text-sm"><b>Cloud AI providers configured:</b> {data.ai_providers.length ? data.ai_providers.map((p) => `${p.name}${p.vision ? ' (vision)' : ''}`).join(', ') : 'none — rule-based answers only; leaf screening and photo OCR are unavailable.'}</section>
    </div>
  );
}

function Farmers() {
  const { data, error, reload } = useLoad(() => get('/farmers'), []);
  return (
    <div className="tile">
      <h1 className="mb-3 text-xl font-extrabold">Farmers</h1>
      <ErrorNote>{error}</ErrorNote>
      <DataTable head={['Name', 'Mobile', 'Farms', 'Joined', 'Status', '']} rows={(data || []).map((f) => [f.name, f.mobile, f.farms, f.joined, f.active ? 'Active' : 'Disabled',
        <button key={f.id} className="btn !py-1" onClick={async () => { await api('admin', `/api/admin/farmers/${f.id}/toggle`, { method: 'POST' }); reload(); }}>{f.active ? 'Disable' : 'Enable'}</button>])} />
    </div>
  );
}

function Prices() {
  const { data, reload } = useLoad(() => get('/prices'), []);
  const blank = { commodity: 'wheat', market: '', state: 'Bihar', on: new Date().toLocaleDateString('en-CA'), min_price: '', max_price: '', modal_price: '', source: 'Admin entry' };
  const [form, setForm] = useState(blank);
  const [msg, setMsg] = useState('');
  const act = async (fn) => { setMsg(''); try { await fn(); reload(); } catch (e) { setMsg(e.message); } };
  const labels = { commodity: 'Commodity', market: 'Market', state: 'State', on: 'Date', min_price: 'Min ₹/q', modal_price: 'Modal ₹/q', max_price: 'Max ₹/q', source: 'Source' };
  return (
    <div className="space-y-3">
      <form className="tile space-y-3" onSubmit={(e) => { e.preventDefault(); act(async () => { await api('admin', '/api/admin/prices', { method: 'POST', body: form }); setForm(blank); }); }}>
        <h1 className="text-xl font-extrabold">Market prices</h1>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {Object.entries(labels).map(([k, l]) => <Field key={k} label={l}><input className="input" required type={k === 'on' ? 'date' : k.endsWith('price') ? 'number' : 'text'} min="0" value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></Field>)}
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn-go">Add price</button>
          <label className="btn">Upload CSV<input type="file" accept=".csv" className="sr-only" onChange={(e) => { const file = e.target.files[0]; e.target.value = ''; if (file) act(async () => { const r = await api('admin', '/api/admin/prices/csv', { method: 'POST', file }); setMsg(`Added ${r.added}. Failed lines: ${r.failed_lines.join(', ') || 'none'}`); }); }} /></label>
        </div>
        <p className="text-xs text-soft">CSV columns: commodity,market,state,on,min_price,max_price,modal_price,source (date as YYYY-MM-DD)</p>
        {msg && <p className="text-sm text-leaf">{msg}</p>}
      </form>
      <div className="tile"><DataTable head={['Date', 'Commodity', 'Market', 'State', 'Min', 'Modal', 'Max', '']} rows={(data || []).map((p) => [p.on, p.commodity, p.market, p.state, p.min_price, p.modal_price, p.max_price,
        <button key={p.id} className="btn !py-1" onClick={() => act(() => api('admin', `/api/admin/prices/${p.id}`, { method: 'DELETE' }))}>Delete</button>])} /></div>
    </div>
  );
}

function Rules() {
  const { data, reload } = useLoad(() => get('/thresholds'), []);
  const [edit, setEdit] = useState({});
  const [msg, setMsg] = useState('');
  if (!data) return null;
  return (
    <form className="tile max-w-4xl space-y-3" onSubmit={async (e) => { e.preventDefault(); try { await api('admin', '/api/admin/thresholds', { method: 'PUT', body: Object.fromEntries(Object.entries(edit).filter(([, v]) => v !== '').map(([k, v]) => [k, Number(v)])) }); setEdit({}); setMsg('Saved. New reports use these values.'); reload(); } catch (err) { setMsg(err.message); } }}>
      <h1 className="text-xl font-extrabold">Risk rule thresholds</h1>
      <p className="text-sm text-soft">Starting values are placeholders. An agriculture expert should confirm them crop-wise before real use.</p>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
        {Object.entries(data.current).map(([k, v]) => <Field key={k} label={`${k} (default ${data.defaults[k]})`}><input type="number" step="any" className="input" value={edit[k] ?? v} onChange={(e) => setEdit({ ...edit, [k]: e.target.value })} /></Field>)}
      </div>
      <button className="btn-go" disabled={!Object.keys(edit).length}>Save thresholds</button>
      {msg && <p className="text-sm text-leaf">{msg}</p>}
    </form>
  );
}

function AuditLog() {
  const { data } = useLoad(() => get('/audit'), []);
  return <div className="tile"><h1 className="mb-3 text-xl font-extrabold">Audit log (latest 100)</h1><DataTable head={['Time', 'Who', 'Action', 'Detail']} rows={(data || []).map((a) => [new Date(a.at).toLocaleString('en-IN'), a.actor, a.action, a.detail])} /></div>;
}

export default function AdminApp() {
  const tabs = [
    { to: '/admin', icon: LayoutDashboard, label: 'Overview' }, { to: '/admin/farmers', icon: Users, label: 'Farmers' },
    { to: '/admin/prices', icon: IndianRupee, label: 'Market prices' }, { to: '/admin/rules', icon: SlidersHorizontal, label: 'Risk rules' },
    { to: '/admin/audit', icon: ScrollText, label: 'Audit log' },
  ];
  return (
    <Shell role="admin" tabs={tabs}>
      <Routes>
        <Route index element={<Overview />} /><Route path="farmers" element={<Farmers />} /><Route path="prices" element={<Prices />} />
        <Route path="rules" element={<Rules />} /><Route path="audit" element={<AuditLog />} />
      </Routes>
    </Shell>
  );
}
