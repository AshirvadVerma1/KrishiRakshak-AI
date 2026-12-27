import { useState } from 'react';
import { AlertTriangle, CheckCircle2, CircleHelp, OctagonAlert, Table2, BarChart3 } from 'lucide-react';
import { useLang } from '../context/Lang';

export const LEVEL = {
  high: { color: '#eb6263', icon: OctagonAlert, en: 'High', hi: 'गंभीर' },
  watch: { color: '#ffb454', icon: AlertTriangle, en: 'Watch', hi: 'ध्यान दें' },
  ok: { color: '#3fcf5a', icon: CheckCircle2, en: 'OK', hi: 'ठीक' },
  unknown: { color: '#9fb4bd', icon: CircleHelp, en: 'Unknown', hi: 'जानकारी कम' },
};

// Status is always icon + word, never colour alone.
export function Badge({ level }) {
  const { pick } = useLang();
  const L = LEVEL[level] || LEVEL.unknown;
  return <span className="inline-flex items-center gap-1 text-xs font-bold whitespace-nowrap"><L.icon size={14} color={L.color} />{pick(L)}</span>;
}

export function Kpi({ label, value, unit, sub }) {
  return (
    <div className="tile !p-3">
      <div className="text-xs text-soft">{label}</div>
      <div className="mt-1 text-2xl font-extrabold leading-tight">{value ?? '—'}{value != null && unit && <span className="ml-1 text-sm font-medium text-soft">{unit}</span>}</div>
      {sub && <div className="text-xs text-soft mt-0.5">{sub}</div>}
    </div>
  );
}

export function Tile({ title, note, className = '', table, children }) {
  const { t } = useLang();
  const [asTable, setAsTable] = useState(false);
  return (
    <section className={`tile ${className}`}>
      <div className="mb-2 flex items-start gap-2">
        <div className="min-w-0">
          <h3 className="font-bold text-sm">{title}</h3>
          {note && <p className="text-[11px] text-soft">{note}</p>}
        </div>
        {table && table.rows.length > 0 && (
          <button className="no-print ml-auto text-soft hover:text-ink cursor-pointer" onClick={() => setAsTable(!asTable)} aria-label={asTable ? t('Show chart', 'चार्ट दिखाएँ') : t('Show table', 'तालिका दिखाएँ')} title={asTable ? 'Chart' : 'Table'}>
            {asTable ? <BarChart3 size={16} /> : <Table2 size={16} />}
          </button>
        )}
      </div>
      {asTable ? <DataTable head={table.head} rows={table.rows} /> : children}
    </section>
  );
}

export function DataTable({ head, rows }) {
  return (
    <div className="overflow-auto max-h-64">
      <table className="w-full text-xs">
        <thead><tr>{head.map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className="td">{c ?? '—'}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

export const Empty = ({ children }) => <div className="grid h-40 place-items-center text-center text-sm text-soft px-4">{children}</div>;
export const ErrorNote = ({ children }) => (children ? <p role="alert" className="my-2 rounded-xl border border-[#eb6263]/60 bg-[#eb6263]/10 px-3 py-2 text-sm">{children}</p> : null);

export function Field({ label, children }) {
  return <label className="block text-xs text-soft space-y-1"><span>{label}</span>{children}</label>;
}
