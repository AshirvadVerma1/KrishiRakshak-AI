import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export const C = ['#338ced', '#e76624', '#00a888']; // validated for the dark surface
const axis = { stroke: '#a9c0c0', tick: { fill: '#a9c0c0', fontSize: 11 }, tickLine: false };
const tip = { contentStyle: { background: '#0a1c26', border: '1px solid #ffffff33', borderRadius: 10, fontSize: 12 }, labelStyle: { color: '#f2f7f4' }, itemStyle: { color: '#f2f7f4' } };
const short = (d) => (typeof d === 'string' && d.length === 10 ? `${d.slice(8)}/${d.slice(5, 7)}` : d);
export const monthYear = (d) => new Date(`${d}T00:00`).toLocaleDateString('en-IN', { month: 'short', year: '2-digit' });
const grid = <CartesianGrid stroke="#ffffff14" vertical={false} />;

export function Lines({ data, x = 'date', series, unit = '', height = 190, domain = ['auto', 'auto'], xFormat = short, yFormat }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 6, right: 8, left: -18, bottom: 0 }}>
        {grid}
        <XAxis dataKey={x} {...axis} tickFormatter={xFormat} minTickGap={22} />
        <YAxis {...axis} domain={domain} tickFormatter={yFormat} width={52} />
        <Tooltip {...tip} formatter={(v) => `${v} ${unit}`} />
        {series.length > 1 && <Legend wrapperStyle={{ fontSize: 11 }} formatter={(v) => <span style={{ color: '#f2f7f4' }}>{v}</span>} />}
        {series.map((s, i) => <Line key={s.key} dataKey={s.key} name={s.name} stroke={C[i]} strokeWidth={2} strokeDasharray={s.dash} dot={data.length < 15 ? { r: 3 } : false} connectNulls />)}
      </LineChart>
    </ResponsiveContainer>
  );
}

export function Bars({ data, x = 'date', y, name, unit = '', height = 190, onPick, picked }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 6, right: 8, left: -18, bottom: 0 }} onClick={onPick ? (e) => e?.activeLabel && onPick(e.activeLabel) : undefined} style={onPick ? { cursor: 'pointer' } : undefined}>
        {grid}
        <XAxis dataKey={x} {...axis} tickFormatter={short} minTickGap={8} />
        <YAxis {...axis} width={52} allowDecimals={data.some((d) => !Number.isInteger(d[y]))} />
        <Tooltip {...tip} cursor={{ fill: '#ffffff0d' }} formatter={(v) => `${v} ${unit}`} />
        <Bar dataKey={y} name={name} fill={C[0]} radius={[4, 4, 0, 0]} maxBarSize={36}>
          {data.map((d) => <Cell key={d[x]} fillOpacity={picked && d[x] !== picked ? 0.35 : 1} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
