import { useCallback, useState } from 'react';
import { BarChart3, Bell, Bot, Droplets, FlaskConical, History, Leaf, MapPin, Shield } from 'lucide-react';
import { Route, Routes, useNavigate } from 'react-router-dom';
import Shell from '../components/Shell';
import { ErrorNote } from '../components/ui';
import { useLang } from '../context/Lang';
import { useLoad } from '../hooks/useLoad';
import { api } from '../services/api';
import Report from './farmer/Report';
import FarmForm from './farmer/FarmForm';
import { Ask, HistoryPage, Irrigation, Plant, Privacy, Soil, Alerts } from './farmer/Tools';

export default function FarmerApp() {
  const { t } = useLang();
  const nav = useNavigate();
  const [farmId, setFarmId] = useState(null);
  const farms = useLoad(() => api('farmer', '/api/farmer/farms'), []);
  const id = farms.data?.find((f) => f.id === farmId)?.id ?? farms.data?.[0]?.id;
  const dash = useLoad((refresh) => (id ? api('farmer', `/api/farmer/farms/${id}/dashboard${refresh === true ? '?refresh=true' : ''}`) : Promise.resolve(null)), [id]);
  const data = dash.data?.farm.id === id ? dash.data : null;

  const saved = useCallback(async (farm) => {
    await farms.reload(); setFarmId(farm.id);
    if (farm.id === id) dash.reload();
    nav('/farmer');
  }, [farms, dash, id, nav]);

  const tabs = [
    { to: '/farmer', icon: BarChart3, label: t('Report', 'रिपोर्ट') },
    { to: '/farmer/farm', icon: MapPin, label: t('My farms', 'मेरे खेत') },
    { to: '/farmer/soil', icon: FlaskConical, label: t('Soil', 'मिट्टी') },
    { to: '/farmer/plant', icon: Leaf, label: t('Leaf check', 'पत्ती जाँच') },
    { to: '/farmer/water', icon: Droplets, label: t('Irrigation', 'सिंचाई') },
    { to: '/farmer/ask', icon: Bot, label: t('Ask AI', 'AI से पूछें') },
    { to: '/farmer/alerts', icon: Bell, label: t('Alerts', 'अलर्ट') },
    { to: '/farmer/history', icon: History, label: t('History', 'इतिहास') },
    { to: '/farmer/data', icon: Shield, label: t('My data', 'मेरा डेटा') },
  ];
  const props = { farmId: id, data, reload: dash.reload };
  const needFarm = (el) => (id ? el : <FarmForm onSaved={saved} />);

  return (
    <Shell role="farmer" tabs={tabs} badge={{ '/farmer/alerts': data?.alerts.filter((a) => !a.read).length || 0 }}>
      {farms.data?.length > 0 && (
        <div className="no-print mb-3 flex flex-wrap items-center gap-2">
          <label className="text-xs text-soft" htmlFor="farm">{t('Farm', 'खेत')}</label>
          <select id="farm" className="input !w-auto" value={id} onChange={(e) => setFarmId(Number(e.target.value))}>
            {farms.data.map((f) => <option key={f.id} value={f.id}>{f.name} · {f.crop} · {f.place}</option>)}
          </select>
          {dash.loading && <span className="text-xs text-soft">{t('Loading…', 'लोड हो रहा है…')}</span>}
        </div>
      )}
      <ErrorNote>{farms.error || dash.error}</ErrorNote>
      {!farms.data ? <p className="text-soft">{t('Loading…', 'लोड हो रहा है…')}</p> : (
        <Routes>
          <Route index element={needFarm(<Report {...props} />)} />
          <Route path="farm" element={<FarmForm key={id} farms={farms.data} farmId={id} onSaved={saved} onDeleted={async () => { setFarmId(null); await farms.reload(); }} />} />
          <Route path="soil" element={needFarm(<Soil {...props} />)} />
          <Route path="plant" element={needFarm(<Plant {...props} />)} />
          <Route path="water" element={needFarm(<Irrigation {...props} />)} />
          <Route path="ask" element={needFarm(<Ask key={id} {...props} />)} />
          <Route path="alerts" element={needFarm(<Alerts {...props} />)} />
          <Route path="history" element={needFarm(<HistoryPage {...props} />)} />
          <Route path="data" element={<Privacy />} />
        </Routes>
      )}
    </Shell>
  );
}
