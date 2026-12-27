import { createContext, useContext, useEffect, useMemo, useState } from 'react';

const Ctx = createContext(null);

export function LangProvider({ children }) {
  const [lang, setLang] = useState(() => { try { return localStorage.getItem('lang') === 'hi' ? 'hi' : 'en'; } catch { return 'en'; } });
  useEffect(() => { document.documentElement.lang = lang; try { localStorage.setItem('lang', lang); } catch { /* private mode */ } }, [lang]);
  const value = useMemo(() => ({
    lang,
    toggle: () => setLang((l) => (l === 'en' ? 'hi' : 'en')),
    t: (en, hi) => (lang === 'hi' ? hi : en),
    pick: (obj) => (obj ? obj[lang] ?? obj.en : ''),
  }), [lang]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useLang = () => useContext(Ctx);
