import { useState } from 'react';
import { Download, Printer, RefreshCw } from 'lucide-react';
import { Bars, Lines, monthYear } from '../../components/charts';
import { Badge, DataTable, Empty, Kpi, LEVEL, Tile } from '../../components/ui';
import { useLang } from '../../context/Lang';
import { download, toCsv } from '../../services/api';

const when = (iso) => (iso ? new Date(iso).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '—');

function Meter({ r }) {
  const { pick } = useLang();
  const ref = { ph: [6.5, 7.5, 14], ec: [0, 1, 4], oc: [0.5, 0.75, 1.5], n: [280, 560, 840], p: [10, 25, 50], k: [110, 280, 420] }[r.key];
  const max = Math.max(ref[2], r.value);
  return (
    <div>
      <div className="flex justify-between gap-2 text-xs"><span>{r.name}</span><span className="font-bold">{r.value} <span className="font-normal text-soft">{r.unit}</span></span></div>
      <div className="relative mt-1 h-2 rounded-full bg-white/10" role="img" aria-label={`${r.name} ${r.value}, ${pick(r.note)}`}>
        <div className="absolute h-2 bg-white/20" style={{ left: `${(ref[0] / max) * 100}%`, width: `${((ref[1] - ref[0]) / max) * 100}%` }} />
        <div className="absolute -top-0.5 h-3 w-3 -translate-x-1/2 rounded-full ring-2 ring-panel" style={{ left: `${Math.min(100, (r.value / max) * 100)}%`, background: LEVEL[r.status].color }} />
      </div>
      <div className="mt-0.5 flex justify-between text-[11px] text-soft"><span>{pick(r.note)}</span><Badge level={r.status} /></div>
    </div>
  );
}

export default function Report({ data, reload }) {
  const { t, pick } = useLang();
  const [days, setDays] = useState(90);
  const [risk, setRisk] = useState(null);   // cross-filter: risk category
  const [day, setDay] = useState(null);     // cross-filter: forecast day
  if (!data) return <p className="text-soft">{t('Preparing your report…', 'आपकी रिपोर्ट बन रही है…')}</p>;

  const { farm, crop, forecast: w, history, risks, alerts, soil_latest: soil, soil_reports: reports, irrigation_plan: plan, market } = data;
  const fc = w?.days || [];
  const sel = fc.find((d) => d.date === day) || fc[0];
  const hist = history?.series.slice(-days) || [];
  const attention = risks.filter((r) => r.level === 'high' || r.level === 'watch').length;
  const shown = risk ? risks.filter((r) => r.category === risk) : risks;
  const lastIrr = data.irrigations.map((i) => i.on).sort().at(-1);

  function exportCsv() {
    const rows = [['KrishiRakshak AI report', farm.name, farm.crop, farm.place, new Date().toISOString()], [], ['Risk', 'Level', 'Concern', 'Observations', 'Missing', 'Next checks', 'Sources']];
    risks.forEach((r) => rows.push([pick(r.title), r.level, pick(r.concern), r.observations.map(pick).join('; '), r.missing.map(pick).join('; '), r.checks.map(pick).join('; '), r.sources.join('; ')]));
    rows.push([], ['Date', 'Tmax C', 'Tmin C', 'Rain mm', 'Humidity %', 'Soil moisture m3/m3']);
    fc.forEach((d) => rows.push([d.date, d.tmax, d.tmin, d.rain, d.humidity, d.soil_root]));
    rows.push([], ['Soil value', 'Value', 'Unit', 'Band']);
    soil.forEach((s) => rows.push([s.name, s.value, s.unit, s.note.en]));
    download(`krishirakshak-${farm.name.replace(/\W+/g, '-')}.csv`, toCsv(rows));
  }

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-2xl bg-cover bg-center p-4" style={{ backgroundImage: 'linear-gradient(90deg,#0a1c26f2,#0a1c2666), url(/img/field.jpg)' }}>
        <h1 className="text-xl font-extrabold sm:text-2xl">{farm.name} — {t('Farm report', 'खेत रिपोर्ट')}</h1>
        <p className="text-sm text-soft">{farm.crop} · {farm.place}{farm.state ? `, ${farm.state}` : ''}{farm.area_acres ? ` · ${farm.area_acres} ${t('acres', 'एकड़')}` : ''} · {t('weather updated', 'मौसम अपडेट')} {when(w?.fetched_at)}</p>
        {w?.stale && <p className="text-sm font-bold text-[#ffb454]">⚠ {t(`Showing saved weather, ${w.age_hours} hours old.`, `पुराना सेव मौसम दिख रहा है, ${w.age_hours} घंटे पहले का।`)}</p>}
        <div className="no-print mt-3 flex flex-wrap gap-2">
          <button className="btn" onClick={() => reload(true)}><RefreshCw size={14} />{t('Refresh', 'ताज़ा करें')}</button>
          <button className="btn" onClick={exportCsv}><Download size={14} />CSV</button>
          <button className="btn" onClick={() => window.print()}><Printer size={14} />{t('Print / PDF', 'प्रिंट / PDF')}</button>
          <label className="btn">{t('History', 'इतिहास')}
            <select className="bg-transparent" value={days} onChange={(e) => setDays(Number(e.target.value))}>
              {[30, 60, 90].map((d) => <option key={d} value={d} className="bg-panel">{d} {t('days', 'दिन')}</option>)}
            </select>
          </label>
          {(risk || day) && <button className="btn-go" onClick={() => { setRisk(null); setDay(null); }}>{t('Clear filters', 'फ़िल्टर हटाएँ')}</button>}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 2xl:grid-cols-8">
        <Kpi label={t('Temperature now', 'अभी तापमान')} value={w?.current.temp} unit="°C" />
        <Kpi label={t('Humidity', 'नमी')} value={w?.current.humidity} unit="%" />
        <Kpi label={t('Wind', 'हवा')} value={w?.current.wind} unit="km/h" sub={w ? `${w.current.wind_dir}°` : null} />
        <Kpi label={t('Rain, 3 days', '3 दिन बारिश')} value={w ? Math.round(fc.slice(0, 3).reduce((a, d) => a + d.rain, 0) * 10) / 10 : null} unit="mm" />
        <Kpi label={t('Soil moisture (model)', 'मिट्टी नमी (अनुमान)')} value={fc[0]?.soil_root} unit="m³/m³" />
        <Kpi label={t('Days after sowing', 'बुवाई के दिन')} value={crop.das} sub={crop.stage} />
        <Kpi label={t('Last irrigation', 'आखिरी सिंचाई')} value={lastIrr ? lastIrr.slice(8) + '/' + lastIrr.slice(5, 7) : null} />
        <Kpi label={t('Risks to review', 'जोखिम देखें')} value={`${attention}/${risks.length}`} sub={`${alerts.length} ${t('open alerts', 'अलर्ट')}`} />
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" role="group" aria-label={t('Risk filter', 'जोखिम फ़िल्टर')}>
        {risks.map((r) => (
          <button key={r.category} aria-pressed={risk === r.category} onClick={() => setRisk(risk === r.category ? null : r.category)}
            className={`tile !p-3 cursor-pointer text-left ${risk === r.category ? '!border-leaf' : ''} ${risk && risk !== r.category ? 'opacity-45' : ''}`} style={{ borderTop: `3px solid ${LEVEL[r.level].color}` }}>
            <div className="text-xs font-bold">{pick(r.title)}</div><Badge level={r.level} />
          </button>
        ))}
      </div>

      <div className="grid gap-3 lg:grid-cols-12">
        <Tile className="lg:col-span-12" title={t('Risk details: why, and what next', 'जोखिम विवरण: क्यों, और आगे क्या')} note={t('Click a risk card above to filter.', 'ऊपर किसी जोखिम पर क्लिक करें।')}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-xs">
              <thead><tr>{[t('Risk', 'जोखिम'), t('Level', 'स्तर'), t('Concern and observations', 'चिंता और कारण'), t('Missing', 'अधूरा'), t('Check next', 'आगे जाँचें'), t('Source and certainty', 'स्रोत और भरोसा')].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
              <tbody>{shown.map((r) => (
                <tr key={r.category}>
                  <td className="td font-bold">{pick(r.title)}</td><td className="td"><Badge level={r.level} /></td>
                  <td className="td">{pick(r.concern)}{r.observations.map((o, i) => <div key={i} className="text-soft">• {pick(o)}</div>)}</td>
                  <td className="td">{r.missing.map(pick).join(', ') || '—'}</td>
                  <td className="td">{r.checks.map((c, i) => <div key={i}>{pick(c)}</div>)}</td>
                  <td className="td text-soft">{r.sources.join(', ') || '—'}<div className="italic">{pick(r.uncertainty)}</div></td>
                </tr>))}</tbody>
            </table>
          </div>
        </Tile>

        <Tile className="lg:col-span-6" title={t('Temperature, next 7 days', 'तापमान, अगले 7 दिन')} note="°C · Open-Meteo" table={{ head: [t('Date', 'तारीख'), 'Max °C', 'Min °C'], rows: fc.map((d) => [d.date, d.tmax, d.tmin]) }}>
          {w ? <Lines data={fc} unit="°C" series={[{ key: 'tmax', name: t('Maximum', 'अधिकतम') }, { key: 'tmin', name: t('Minimum', 'न्यूनतम'), dash: '5 4' }]} /> : <Empty>{t('No forecast. Check the farm location and press Refresh.', 'अनुमान नहीं मिला। location जाँचें और ताज़ा करें।')}</Empty>}
        </Tile>
        <Tile className="lg:col-span-4" title={t('Rain, next 7 days', 'बारिश, अगले 7 दिन')} note={t('mm · click a day to see details', 'mm · विवरण के लिए दिन पर क्लिक करें')} table={{ head: [t('Date', 'तारीख'), 'mm', '%'], rows: fc.map((d) => [d.date, d.rain, d.rain_prob]) }}>
          {w ? <Bars data={fc} y="rain" name={t('Rain', 'बारिश')} unit="mm" picked={day} onPick={(d) => setDay(d === day ? null : d)} /> : <Empty>—</Empty>}
        </Tile>
        <section className="tile lg:col-span-2 text-sm">
          <h3 className="font-bold">{t('Selected day', 'चुना हुआ दिन')}</h3>
          {sel ? (<dl className="mt-2 space-y-1 text-xs">{[[t('Date', 'तारीख'), sel.date], [t('Rain chance', 'बारिश संभावना'), `${sel.rain_prob ?? '—'}%`], [t('Rain', 'बारिश'), `${sel.rain} mm`], [t('Max/Min', 'अधिक/कम'), `${sel.tmax}/${sel.tmin}°C`], [t('Humidity', 'नमी'), `${Math.round(sel.humidity)}%`], [t('Max wind', 'तेज़ हवा'), `${sel.wind_max} km/h`]].map(([k, v]) => <div key={k} className="flex justify-between gap-2"><dt className="text-soft">{k}</dt><dd className="font-bold">{v}</dd></div>)}</dl>) : <Empty>—</Empty>}
        </section>

        <Tile className="lg:col-span-4" title={t('Soil moisture forecast', 'मिट्टी नमी अनुमान')} note="m³/m³ · weather model" table={{ head: [t('Date', 'तारीख'), '0-1 cm', '3-9 cm'], rows: fc.map((d) => [d.date, d.soil_top, d.soil_root]) }}>
          {w ? <Lines data={fc} unit="m³/m³" series={[{ key: 'soil_top', name: '0-1 cm' }, { key: 'soil_root', name: '3-9 cm' }]} /> : <Empty>—</Empty>}
        </Tile>
        <Tile className="lg:col-span-4" title={t('Root-zone wetness: this year vs last', 'जड़ क्षेत्र की नमी: इस साल बनाम पिछला')} note={`0-1 index · NASA POWER · ${history?.resolution || ''}`} table={{ head: [t('Date', 'तारीख'), t('This year', 'इस साल'), t('Last year', 'पिछला साल')], rows: hist.map((d) => [d.date, d.soil_root, d.soil_root_last]) }}>
          {history ? <Lines data={hist} domain={[0, 1]} series={[{ key: 'soil_root', name: t('This year', 'इस साल') }, { key: 'soil_root_last', name: t('Last year', 'पिछला साल'), dash: '5 4' }]} /> : <Empty>{t('History not available.', 'इतिहास उपलब्ध नहीं।')}</Empty>}
        </Tile>
        <Tile className="lg:col-span-4" title={t('Past rain', 'पिछली बारिश')} note="mm/day · NASA POWER" table={{ head: [t('Date', 'तारीख'), 'mm'], rows: hist.map((d) => [d.date, d.rain]) }}>
          {history ? <Bars data={hist} y="rain" name={t('Rain', 'बारिश')} unit="mm" /> : <Empty>—</Empty>}
        </Tile>

        <Tile className="lg:col-span-4" title={t('Soil health (latest report)', 'मिट्टी की सेहत (नई रिपोर्ट)')} note={t('Shaded part = reference band. Values are from the test date.', 'हल्का हिस्सा = संदर्भ सीमा। मान जाँच के दिन के हैं।')}>
          {soil.length ? <div className="space-y-3">{soil.map((r) => <Meter key={r.key} r={r} />)}</div> : <Empty>{t('Add a soil report to see this.', 'देखने के लिए मिट्टी रिपोर्ट जोड़ें।')}</Empty>}
        </Tile>
        <Tile className="lg:col-span-4" title={t('Soil report history', 'मिट्टी रिपोर्ट इतिहास')} note={t('pH across test dates', 'अलग-अलग जाँच में pH')} table={{ head: [t('Tested', 'जाँच'), 'pH', 'OC', 'N', 'P', 'K'], rows: reports.map((r) => [r.tested_on, r.ph, r.oc, r.n, r.p, r.k]) }}>
          {reports.filter((r) => r.ph != null && r.tested_on).length > 1 ? <Lines data={reports.filter((r) => r.ph != null && r.tested_on)} x="tested_on" xFormat={monthYear} yFormat={(v) => v.toFixed(1)} domain={[(min) => Math.floor(min * 2 - 1) / 2, (max) => Math.ceil(max * 2 + 1) / 2]} series={[{ key: 'ph', name: 'pH' }]} /> : <Empty>{t('A trend appears after two dated reports.', 'दो तारीख वाली रिपोर्ट के बाद रुझान दिखेगा।')}</Empty>}
        </Tile>
        <Tile className="lg:col-span-4" title={t('Irrigation planning', 'सिंचाई योजना')} note={t('No water quantity is suggested.', 'पानी की मात्रा नहीं बताई जाती।')}>
          <ul className="space-y-2 text-sm">{plan.notes.map((n, i) => <li key={i} className="border-l-2 border-leaf pl-2">{pick(n)}</li>)}</ul>
          {plan.missing.length > 0 && <p className="mt-3 text-xs text-[#ffb454]">{t('Missing: ', 'अधूरा: ')}{plan.missing.map(pick).join(', ')}</p>}
          <h4 className="mt-4 text-xs font-bold text-soft">{t('Crop stage', 'फसल अवस्था')} ({crop.stage_source === 'farmer' ? t('your choice', 'आपका चुना') : t('estimated', 'अनुमानित')})</h4>
          <ol className="mt-1 flex flex-wrap gap-1">{crop.stages.map((s) => <li key={s} className={`rounded-full px-2 py-0.5 text-[11px] ${s === crop.stage ? 'bg-leaf font-bold text-night' : 'bg-white/10 text-soft'}`}>{s}</li>)}</ol>
        </Tile>

        <Tile className="lg:col-span-6" title={t('Mandi prices', 'मंडी भाव')} note={t('₹ per quintal, modal price entered by admin', '₹ प्रति क्विंटल, admin द्वारा दर्ज modal भाव')} table={{ head: [t('Market', 'मंडी'), t('Date', 'तारीख'), 'Min', 'Modal', 'Max', t('Source', 'स्रोत')], rows: market.map((m) => [m.market, m.on, m.min_price, m.modal_price, m.max_price, m.source]) }}>
          {market.length ? <Bars data={market.slice(0, 6)} x="market" y="modal_price" name="Modal" unit="₹" /> : <Empty>{t('No price has been added for this crop.', 'इस फसल का भाव नहीं जोड़ा गया।')}</Empty>}
        </Tile>
        <Tile className="lg:col-span-6" title={t('Open alerts', 'खुले अलर्ट')}>
          {alerts.length ? <DataTable head={[t('Type', 'प्रकार'), t('Message', 'संदेश'), t('Since', 'कब से')]} rows={alerts.map((a) => [a.category, pick(a.message), when(a.created)])} /> : <Empty>{t('No open alerts.', 'कोई अलर्ट नहीं।')}</Empty>}
        </Tile>
      </div>
      <p className="report-sources text-xs text-soft">{t('Sources', 'स्रोत')}: {w?.source || '—'} ({w?.resolution || '—'}); {history?.source || '—'}. {t('Decision support only. Confirm important decisions with your Krishi Vigyan Kendra.', 'यह केवल सलाह है। बड़े फैसले से पहले कृषि विज्ञान केंद्र से पूछें।')}</p>
    </div>
  );
}
