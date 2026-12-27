import { useState } from 'react';
import { LocateFixed, Search, Trash2 } from 'lucide-react';
import { ErrorNote, Field } from '../../components/ui';
import { useLang } from '../../context/Lang';
import { api } from '../../services/api';

const CROPS = ['wheat', 'rice', 'maize', 'potato', 'mustard', 'gram', 'other'];
const KEYS = ['name', 'place', 'district', 'state', 'lat', 'lon', 'crop', 'stage', 'area_acres', 'sowing_date', 'irrigation_method', 'soil_type'];

export default function FarmForm({ farms = [], farmId, onSaved, onDeleted }) {
  const { t } = useLang();
  const current = farms.find((f) => f.id === farmId);
  const [adding, setAdding] = useState(!current);
  const pickFields = (f) => Object.fromEntries(KEYS.map((k) => [k, f?.[k] ?? (k === 'crop' ? 'wheat' : '')]));
  const [form, setForm] = useState(pickFields(current));
  const [places, setPlaces] = useState([]);
  const [error, setError] = useState('');
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const input = (k, label, props = {}) => <Field label={label}><input className="input" value={form[k]} onChange={set(k)} {...props} /></Field>;
  const select = (k, label, options) => <Field label={label}><select className="input" value={form[k]} onChange={set(k)}><option value="">—</option>{options.map((o) => <option key={o} value={o}>{o}</option>)}</select></Field>;

  async function find() {
    setError('');
    try {
      const res = await api('farmer', `/api/farmer/geocode?place=${encodeURIComponent(form.place)}`);
      if (!res.length) setError(t('No place found. Check the spelling.', 'जगह नहीं मिली। spelling जाँचें।'));
      setPlaces(res);
    } catch (e) { setError(e.message); }
  }
  const useGps = () => navigator.geolocation.getCurrentPosition(
    (p) => setForm((f) => ({ ...f, lat: p.coords.latitude.toFixed(4), lon: p.coords.longitude.toFixed(4) })),
    () => setError(t('Location permission was not given.', 'Location की अनुमति नहीं मिली।')));

  async function save(e) {
    e.preventDefault(); setError('');
    if (form.lat === '' || form.lon === '') return setError(t('Set the location: press "Find place" or use GPS.', 'Location चुनें: "जगह खोजें" या GPS दबाएँ।'));
    const body = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v === '' ? null : v]));
    try {
      const farm = await api('farmer', adding ? '/api/farmer/farms' : `/api/farmer/farms/${farmId}`, { method: adding ? 'POST' : 'PUT', body });
      onSaved(farm);
    } catch (err) { setError(err.message); }
    return undefined;
  }
  async function remove() {
    if (!window.confirm(t('Delete this farm and all its records?', 'यह खेत और इसका सारा रिकॉर्ड मिटाएँ?'))) return;
    await api('farmer', `/api/farmer/farms/${farmId}`, { method: 'DELETE' });
    onDeleted();
  }

  return (
    <form onSubmit={save} className="tile max-w-4xl space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-xl font-extrabold">{adding ? t('Add your farm', 'अपना खेत जोड़ें') : t('Edit farm', 'खेत बदलें')}</h2>
        {current && <button type="button" className="btn ml-auto" onClick={() => { setAdding(!adding); setForm(pickFields(adding ? current : null)); }}>{adding ? t('Back to current farm', 'मौजूदा खेत') : t('+ New farm', '+ नया खेत')}</button>}
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {input('name', t('Farm name', 'खेत का नाम'), { required: true })}
        {input('place', t('Village or town (in English)', 'गाँव / शहर (English में)'), { required: true, minLength: 2, placeholder: 'Bihta' })}
        <div className="flex items-end gap-2">
          <button type="button" className="btn" onClick={find} disabled={form.place.length < 2}><Search size={14} />{t('Find place', 'जगह खोजें')}</button>
          <button type="button" className="btn" onClick={useGps}><LocateFixed size={14} />GPS</button>
        </div>
      </div>
      {places.length > 0 && <div className="flex flex-wrap gap-2">{places.map((p) => <button type="button" key={`${p.lat},${p.lon}`} className="btn" onClick={() => { setForm({ ...form, place: p.place, district: p.district || '', state: p.state || '', lat: p.lat, lon: p.lon }); setPlaces([]); }}>{p.place}, {p.district}, {p.state}</button>)}</div>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {input('district', t('District', 'ज़िला'))}
        {input('state', t('State', 'राज्य'))}
        {input('area_acres', t('Area (acres)', 'रकबा (एकड़)'), { type: 'number', step: '0.01', min: '0.01' })}
        {input('lat', 'Latitude', { type: 'number', step: 'any' })}
        {input('lon', 'Longitude', { type: 'number', step: 'any' })}
        {select('crop', t('Crop', 'फसल'), CROPS)}
        {input('sowing_date', t('Sowing date', 'बुवाई तारीख'), { type: 'date' })}
        {input('stage', t('Growth stage (blank = estimate)', 'फसल अवस्था (खाली = अनुमान)'))}
        {select('irrigation_method', t('Irrigation method', 'सिंचाई तरीका'), ['flood', 'furrow', 'sprinkler', 'drip', 'rainfed'])}
        {select('soil_type', t('Soil type', 'मिट्टी प्रकार'), ['loam', 'clay', 'sandy', 'silt'])}
      </div>
      <ErrorNote>{error}</ErrorNote>
      <div className="flex gap-2">
        <button className="btn-go">{t('Save farm', 'खेत सेव करें')}</button>
        {!adding && <button type="button" className="btn ml-auto" onClick={remove}><Trash2 size={14} />{t('Delete farm', 'खेत मिटाएँ')}</button>}
      </div>
    </form>
  );
}
