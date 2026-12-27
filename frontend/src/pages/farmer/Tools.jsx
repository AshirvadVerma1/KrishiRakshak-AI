import { useEffect, useState } from 'react';
import { Camera, Download, FileUp, Mic, Trash2, Volume2, VolumeX } from 'lucide-react';
import { Badge, DataTable, ErrorNote, Field } from '../../components/ui';
import { useLang } from '../../context/Lang';
import { api, clearSession, download } from '../../services/api';

const today = () => new Date().toLocaleDateString('en-CA');
const base = (id) => `/api/farmer/farms/${id}`;

function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const run = async (fn) => {
    setBusy(true); setError('');
    try { await fn(); } catch (e) { setError(e.message); }
    setBusy(false);
  };
  return { busy, error, run };
}

function FilePick({ label, accept, icon: Icon, onFile, disabled }) {
  return (
    <label className="btn focus-within:outline-2">
      <Icon size={15} />{label}
      <input type="file" className="sr-only" accept={accept} disabled={disabled} onChange={(e) => { const f = e.target.files[0]; e.target.value = ''; if (f) onFile(f); }} />
    </label>
  );
}

export function Soil({ farmId, data, reload }) {
  const { t, pick } = useLang();
  const blank = { tested_on: '', ph: '', ec: '', oc: '', n: '', p: '', k: '', fertilizer_advice: '', source: 'manual' };
  const [form, setForm] = useState(blank);
  const [note, setNote] = useState('');
  const { busy, error, run } = useAction();
  useEffect(() => { setForm(blank); setNote(''); }, [farmId]); // eslint-disable-line react-hooks/exhaustive-deps

  const extract = (file) => run(async () => {
    const r = await api('farmer', `${base(farmId)}/soil/extract`, { method: 'POST', file });
    setForm({ ...blank, ...Object.fromEntries(Object.entries(r.values).map(([k, v]) => [k, v ?? ''])), source: file.type === 'application/pdf' ? 'pdf' : 'image' });
    setNote(pick(r.note));
  });
  const save = (e) => {
    e.preventDefault();
    run(async () => {
      await api('farmer', `${base(farmId)}/soil`, { method: 'POST', body: Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v === '' ? null : v])) });
      setForm(blank); setNote(t('Saved.', 'सेव हो गया।')); reload();
    });
  };
  const fields = [['ph', 'pH'], ['ec', 'EC (dS/m)'], ['oc', 'Organic carbon (%)'], ['n', 'N (kg/ha)'], ['p', 'P (kg/ha)'], ['k', 'K (kg/ha)']];
  const advice = data?.soil_reports.findLast((r) => r.fertilizer_advice)?.fertilizer_advice;
  return (
    <div className="max-w-4xl space-y-3">
      <form onSubmit={save} className="tile space-y-3">
        <h2 className="text-xl font-extrabold">{t('Soil Health Card / lab report', 'Soil Health Card / लैब रिपोर्ट')}</h2>
        <p className="text-sm text-soft">{t('Upload a PDF or photo, check every value, then save. Or type the values.', 'PDF या फोटो डालें, हर मान जाँचें, फिर सेव करें। या खुद भरें।')}</p>
        <FilePick label={t('Upload report', 'रिपोर्ट डालें')} icon={FileUp} accept="application/pdf,image/jpeg,image/png,image/webp" onFile={extract} disabled={busy} />
        {note && <p className="text-sm text-leaf">{note}</p>}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Field label={t('Test date', 'जाँच तारीख')}><input type="date" max={today()} className="input" value={form.tested_on} onChange={(e) => setForm({ ...form, tested_on: e.target.value })} /></Field>
          {fields.map(([k, label]) => <Field key={k} label={label}><input type="number" step="any" min="0" className="input" value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></Field>)}
        </div>
        <Field label={t('Fertilizer advice printed on your report', 'रिपोर्ट पर लिखी खाद की सलाह')}><textarea className="input" rows="2" value={form.fertilizer_advice} onChange={(e) => setForm({ ...form, fertilizer_advice: e.target.value })} /></Field>
        <ErrorNote>{error}</ErrorNote>
        <button className="btn-go" disabled={busy}>{t('I have checked these values — save', 'मैंने मान जाँच लिए — सेव करें')}</button>
      </form>
      {advice && <section className="tile"><h3 className="font-bold">{t('Advice from your report', 'आपकी रिपोर्ट की सलाह')}</h3><p className="whitespace-pre-wrap text-sm">{advice}</p><p className="mt-2 text-xs text-soft">{t('Copied from your report, not created by the app. Ask your KVK before applying.', 'यह आपकी रिपोर्ट से है, app ने नहीं बनाया। डालने से पहले KVK से पूछें।')}</p></section>}
      <section className="tile"><h3 className="mb-2 font-bold">{t('Past reports', 'पुरानी रिपोर्ट')}</h3><DataTable head={['Date', 'pH', 'EC', 'OC', 'N', 'P', 'K', 'Source']} rows={(data?.soil_reports || []).map((r) => [r.tested_on, r.ph, r.ec, r.oc, r.n, r.p, r.k, r.source])} /></section>
    </div>
  );
}

const SCAN = {
  screened: ['Possible condition found', 'संभावित समस्या मिली'], uncertain: ['Not sure — no reliable result', 'पक्का नहीं — भरोसेमंद नतीजा नहीं'],
  rejected: ['Photo not usable', 'फोटो काम की नहीं'], unavailable: ['AI service not available (needs a cloud API key)', 'AI सेवा उपलब्ध नहीं (cloud API key चाहिए)'],
};

export function Plant({ farmId, data, reload }) {
  const { t, pick } = useLang();
  const [preview, setPreview] = useState('');
  const [result, setResult] = useState(null);
  const { busy, error, run } = useAction();
  useEffect(() => { setPreview(''); setResult(null); }, [farmId]);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);
  const scan = (file) => { setPreview(URL.createObjectURL(file)); setResult(null); run(async () => { setResult(await api('farmer', `${base(farmId)}/scan`, { method: 'POST', file })); reload(); }); };
  return (
    <div className="max-w-4xl space-y-3">
      <section className="tile space-y-3">
        <h2 className="text-xl font-extrabold">{t('Leaf screening', 'पत्ती की जाँच')}</h2>
        <p className="text-sm text-soft">{t('Take one clear leaf photo in daylight. This is a preliminary screening, not a diagnosis. The photo is not stored.', 'दिन की रोशनी में एक पत्ती की साफ़ फोटो लें। यह शुरुआती जाँच है, पक्की पहचान नहीं। फोटो सेव नहीं होती।')}</p>
        <FilePick label={t('Choose leaf photo', 'पत्ती की फोटो चुनें')} icon={Camera} accept="image/jpeg,image/png,image/webp" onFile={scan} disabled={busy} />
        {busy && <p className="text-sm">{t('Checking…', 'जाँच रहे हैं…')}</p>}
        <ErrorNote>{error}</ErrorNote>
        <div className="flex flex-wrap gap-4">
          {preview && <img src={preview} alt={t('Your leaf photo', 'आपकी पत्ती की फोटो')} className="max-h-64 rounded-xl" />}
          {result && (
            <div className="min-w-64 flex-1 space-y-2 text-sm" aria-live="polite">
              <p className="text-lg font-bold">{t(...SCAN[result.status])}</p>
              {result.quality.problems.map((p, i) => <p key={i}>• {pick(p)}</p>)}
              {result.status === 'screened' && <p><b>{result.result.conditions.map(pick).join(', ')}</b> · {t('confidence', 'भरोसा')}: {result.result.confidence}</p>}
              {result.result?.observations && <p>{pick(result.result.observations)}</p>}
              {result.result?.next_steps && <p className="border-l-2 border-leaf pl-2">{pick(result.result.next_steps)}</p>}
              <p className="text-soft">{t('Show the plant to a Krishi Vigyan Kendra expert before any treatment.', 'कोई भी इलाज करने से पहले कृषि विज्ञान केंद्र के विशेषज्ञ को पौधा दिखाएँ।')}</p>
            </div>
          )}
        </div>
      </section>
      <section className="tile"><h3 className="mb-2 font-bold">{t('Past screenings', 'पुरानी जाँच')}</h3><DataTable head={['Date', 'Result', 'Condition']} rows={(data?.scans || []).map((s) => [s.created.slice(0, 10), t(...SCAN[s.status]), s.status === 'screened' ? s.result.conditions.map(pick).join(', ') : '—'])} /></section>
    </div>
  );
}

export function Irrigation({ farmId, data, reload }) {
  const { t, pick } = useLang();
  const [on, setOn] = useState(today());
  const [note, setNote] = useState('');
  const [obs, setObs] = useState('');
  const { busy, error, run } = useAction();
  const post = (path, body, after) => (e) => { e.preventDefault(); run(async () => { await api('farmer', base(farmId) + path, { method: 'POST', body }); after(); reload(); }); };
  return (
    <div className="grid max-w-5xl gap-3 md:grid-cols-2">
      <form className="tile space-y-3" onSubmit={post('/irrigation', { on, note: note || null, method: data?.farm.irrigation_method }, () => setNote(''))}>
        <h2 className="text-lg font-extrabold">{t('Record irrigation', 'सिंचाई दर्ज करें')}</h2>
        <Field label={t('Date', 'तारीख')}><input type="date" required max={today()} className="input" value={on} onChange={(e) => setOn(e.target.value)} /></Field>
        <Field label={t('Note', 'नोट')}><input className="input" maxLength="200" value={note} onChange={(e) => setNote(e.target.value)} /></Field>
        <button className="btn-go" disabled={busy}>{t('Save', 'सेव करें')}</button>
        <DataTable head={[t('Date', 'तारीख'), t('Method', 'तरीका'), t('Note', 'नोट')]} rows={(data?.irrigations || []).map((i) => [i.on, i.method, i.note])} />
      </form>
      <div className="space-y-3">
        <section className="tile"><h3 className="mb-2 font-bold">{t('Planning insights', 'योजना सुझाव')}</h3>
          <ul className="space-y-2 text-sm">{data?.irrigation_plan.notes.map((n, i) => <li key={i} className="border-l-2 border-leaf pl-2">{pick(n)}</li>)}</ul>
          {data?.irrigation_plan.missing.length > 0 && <p className="mt-2 text-xs text-[#ffb454]">{t('Missing: ', 'अधूरा: ')}{data.irrigation_plan.missing.map(pick).join(', ')}</p>}
        </section>
        <form className="tile space-y-3" onSubmit={post('/observations', { text: obs }, () => setObs(''))}>
          <h3 className="font-bold">{t('What do you see in the field?', 'खेत में आप क्या देख रहे हैं?')}</h3>
          <textarea className="input" required minLength="2" maxLength="500" rows="3" value={obs} onChange={(e) => setObs(e.target.value)} aria-label={t('Observation', 'अवलोकन')} />
          <button className="btn-go" disabled={busy}>{t('Save note', 'नोट सेव करें')}</button>
          <DataTable head={[t('Date', 'तारीख'), t('Note', 'नोट')]} rows={(data?.observations || []).map((o) => [o.created.slice(0, 10), o.text])} />
        </form>
        <ErrorNote>{error}</ErrorNote>
      </div>
    </div>
  );
}

export function Ask({ farmId, reload }) {
  const { t, pick, lang } = useLang();
  const [q, setQ] = useState('');
  const [out, setOut] = useState(null);
  const [listening, setListening] = useState(false);
  const { busy, error, run } = useAction();
  const hush = () => window.speechSynthesis?.cancel();
  useEffect(() => () => hush(), []);
  useEffect(() => { setOut(null); hush(); }, [lang]);
  function speak(text) {
    if (!window.speechSynthesis) return;
    hush();
    const u = new SpeechSynthesisUtterance(text.replace(/[*#•]/g, ''));
    u.lang = lang === 'hi' ? 'hi-IN' : 'en-IN';
    window.speechSynthesis.speak(u);
  }
  const ask = (question) => question.trim() && run(async () => { setOut(await api('farmer', `${base(farmId)}/ask`, { method: 'POST', body: { question, lang } })); reload(); });
  function listen() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return window.alert(t('Voice input works in Chrome.', 'आवाज़ के लिए Chrome इस्तेमाल करें।'));
    hush();
    const r = new SR();
    r.lang = lang === 'hi' ? 'hi-IN' : 'en-IN';
    r.onstart = () => setListening(true);
    r.onend = () => setListening(false);
    r.onresult = (e) => { const said = e.results[0][0].transcript; setQ(said); ask(said); };
    r.start();
    return undefined;
  }
  return (
    <div className="max-w-3xl space-y-3">
      <section className="tile space-y-3">
        <h2 className="text-xl font-extrabold">{t('Ask about your farm', 'अपने खेत के बारे में पूछें')}</h2>
        <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); ask(q); }}>
          <input className="input flex-1 !w-auto" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('e.g. Should I irrigate this week?', 'जैसे: इस हफ्ते सिंचाई करूँ?')} aria-label={t('Question', 'सवाल')} maxLength="1000" />
          <button className="btn-go" disabled={busy}>{t('Ask', 'पूछें')}</button>
          <button type="button" className="btn" onClick={listen} disabled={busy}><Mic size={15} />{listening ? t('Listening…', 'सुन रहा हूँ…') : t('Speak', 'बोलें')}</button>
        </form>
        <button className="btn" disabled={busy} onClick={() => ask(t('Give me a full report of my farm', 'मेरे खेत की पूरी रिपोर्ट बताओ'))}>{t('Full report', 'पूरी रिपोर्ट')}</button>
        <ErrorNote>{error}</ErrorNote>
        {busy && <p className="text-sm">{t('Agents are working…', 'Agents काम कर रहे हैं…')}</p>}
        {out && (
          <div aria-live="polite">
            <p className="whitespace-pre-wrap border-l-4 border-leaf pl-3">{out.answer}</p>
            <div className="mt-2 flex gap-2"><button className="btn" onClick={() => speak(out.answer)}><Volume2 size={15} />{t('Listen', 'सुनें')}</button><button className="btn" onClick={hush}><VolumeX size={15} />{t('Stop', 'रोकें')}</button></div>
          </div>
        )}
      </section>
      {out && <section className="tile"><h3 className="mb-2 font-bold">{t('Which agents worked and what they found', 'किस agent ने क्या पाया')}</h3><DataTable head={['Agent', t('Status', 'स्थिति'), t('Finding', 'नतीजा')]} rows={out.trace.map((s) => [s.agent, <Badge key={s.agent} level={s.status === 'alert' ? 'watch' : s.status === 'missing' ? 'unknown' : 'ok'} />, pick(s.note)])} /></section>}
    </div>
  );
}

export function Alerts({ farmId, data, reload }) {
  const { t, pick } = useLang();
  const { error, run } = useAction();
  return (
    <div className="max-w-3xl space-y-2">
      <h2 className="text-xl font-extrabold">{t('Alerts', 'अलर्ट')}</h2>
      <ErrorNote>{error}</ErrorNote>
      {data?.alerts.length === 0 && <p className="text-soft">{t('No open alerts.', 'कोई अलर्ट नहीं।')}</p>}
      {data?.alerts.map((a) => (
        <article key={a.id} className={`tile flex flex-wrap items-center gap-3 ${a.read ? 'opacity-60' : ''}`}>
          <div className="flex-1"><div className="text-xs uppercase text-soft">{a.category}</div><p>{pick(a.message)}</p></div>
          {!a.read && <button className="btn" onClick={() => run(async () => { await api('farmer', `${base(farmId)}/alerts/${a.id}/read`, { method: 'POST' }); reload(); })}>{t('Mark read', 'पढ़ लिया')}</button>}
        </article>
      ))}
    </div>
  );
}

export function HistoryPage({ data }) {
  const { t } = useLang();
  const block = (title, head, rows) => <section className="tile"><h3 className="mb-2 font-bold">{title}</h3><DataTable head={head} rows={rows} /></section>;
  return (
    <div className="max-w-4xl space-y-3">
      <h2 className="text-xl font-extrabold">{t('Farm history', 'खेत का इतिहास')}</h2>
      {block(t('Previous advice', 'पिछली सलाह'), [t('Date', 'तारीख'), t('Question', 'सवाल'), t('Answer', 'जवाब')], (data?.reports || []).map((r) => [r.created.slice(0, 10), r.question, <span key={r.id} className="whitespace-pre-wrap">{r.data.answer}</span>]))}
      {block(t('Crop history', 'फसल इतिहास'), [t('Crop', 'फसल'), t('Sown', 'बुवाई'), t('Closed', 'बंद')], (data?.crop_history || []).map((c) => [c.crop, c.sowing_date, c.closed.slice(0, 10)]))}
      {block(t('Irrigation', 'सिंचाई'), [t('Date', 'तारीख'), t('Method', 'तरीका')], (data?.irrigations || []).map((i) => [i.on, i.method]))}
    </div>
  );
}

export function Privacy() {
  const { t } = useLang();
  const { busy, error, run } = useAction();
  return (
    <section className="tile max-w-xl space-y-3">
      <h2 className="text-xl font-extrabold">{t('Your data is yours', 'आपका डेटा आपका है')}</h2>
      <p className="text-sm text-soft">{t('Download everything stored about you, or delete your account permanently.', 'अपना पूरा सेव डेटा डाउनलोड करें, या खाता हमेशा के लिए मिटाएँ।')}</p>
      <button className="btn" disabled={busy} onClick={() => run(async () => download('my-krishirakshak-data.json', JSON.stringify(await api('farmer', '/api/farmer/export'), null, 2), 'application/json'))}><Download size={15} />{t('Download my data', 'मेरा डेटा डाउनलोड')}</button>
      <button className="btn" disabled={busy} onClick={() => window.confirm(t('Delete your account and all farms? This cannot be undone.', 'खाता और सारे खेत मिटाएँ? वापस नहीं होगा।')) && run(async () => { await api('farmer', '/api/farmer/account', { method: 'DELETE' }); clearSession('farmer'); window.location.assign('/'); })}><Trash2 size={15} />{t('Delete my account', 'मेरा खाता मिटाएँ')}</button>
      <ErrorNote>{error}</ErrorNote>
    </section>
  );
}
