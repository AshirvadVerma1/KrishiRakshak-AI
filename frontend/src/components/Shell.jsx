import { LogOut, Sprout } from 'lucide-react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useLang } from '../context/Lang';
import { clearSession, getSession } from '../services/api';

export default function Shell({ role, tabs, badge, children }) {
  const { t, toggle, lang } = useLang();
  const nav = useNavigate();
  return (
    <div className="min-h-screen lg:flex">
      <aside className="no-print border-line bg-panel lg:sticky lg:top-0 lg:h-screen lg:w-56 lg:shrink-0 lg:border-r flex lg:flex-col gap-2 p-3 overflow-x-auto">
        <Link to="/" className="flex items-center gap-2 font-extrabold px-2 py-1 whitespace-nowrap"><Sprout size={20} className="text-leaf" />KrishiRakshak</Link>
        <nav className="flex lg:flex-col gap-1 lg:mt-3">
          {tabs.map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to} end className={({ isActive }) => `flex items-center gap-2 rounded-xl px-3 py-2 text-sm whitespace-nowrap ${isActive ? 'bg-leaf text-night font-bold' : 'text-soft hover:bg-white/5'}`}>
              <Icon size={17} />{label}
              {badge?.[to] > 0 && <span className="ml-auto rounded-full bg-[#ffb454] px-1.5 text-xs font-bold text-night">{badge[to]}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="flex lg:flex-col gap-2 lg:mt-auto ml-auto lg:ml-0">
          <div className="hidden lg:block px-2 text-xs text-soft">{getSession(role)?.name} · {role === 'admin' ? 'Admin' : t('Farmer', 'किसान')}</div>
          <button className="btn" onClick={toggle}>{lang === 'en' ? 'हिन्दी' : 'English'}</button>
          <button className="btn" onClick={() => { clearSession(role); nav(`/${role}/login`); }}><LogOut size={15} />{t('Log out', 'लॉग आउट')}</button>
        </div>
      </aside>
      <main className="flex-1 min-w-0 p-3 sm:p-5">{children}</main>
    </div>
  );
}
