import { useState } from 'react';
import { ShieldCheck, Sprout } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ErrorNote } from '../components/ui';
import { useLang } from '../context/Lang';
import { api, setSession } from '../services/api';

export default function Login({ role }) {
  const { t, toggle, lang } = useLang();
  const nav = useNavigate();
  const admin = role === 'admin';
  const [signup, setSignup] = useState(false);
  const [form, setForm] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const field = (name, label, props) => (
    <label className="block space-y-1 text-sm"><span>{label}</span>
      <input className="input" name={name} required value={form[name] || ''} onChange={(e) => setForm({ ...form, [name]: e.target.value })} {...props} />
    </label>
  );

  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const s = await api(null, `/api/auth/${role}/${signup ? 'register' : 'login'}`, { method: 'POST', body: form });
      setSession(role, s); nav(`/${role}`);
    } catch (err) { setError(err.message); }
    setBusy(false);
  }

  return (
    <div className="grid min-h-screen place-items-center bg-cover bg-center p-4" style={{ backgroundImage: `linear-gradient(${admin ? '#07151dcc,#07151dee' : '#0a1c2655,#0a1c26cc'}), url(/img/${admin ? 'admin' : 'farmer'}.jpg)` }}>
      <form onSubmit={submit} className={`glass w-full max-w-sm space-y-4 p-7 ${admin ? 'border-[#8ab4f8]/50' : ''}`}>
        <div className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 font-extrabold"><Sprout size={18} className="text-leaf" />KrishiRakshak</Link>
          <button type="button" className="btn !py-1" onClick={toggle}>{lang === 'en' ? 'हिन्दी' : 'English'}</button>
        </div>
        <div>
          <h1 className="flex items-center gap-2 text-3xl font-extrabold">{admin && <ShieldCheck />}{admin ? 'Admin login' : signup ? t('Create farmer account', 'किसान खाता बनाएँ') : t('Farmer login', 'किसान लॉगिन')}</h1>
          <p className="text-sm text-soft">{admin ? 'Restricted area for platform staff.' : t('Your farm report is one step away.', 'आपके खेत की रिपोर्ट एक कदम दूर है।')}</p>
        </div>
        {admin ? field('email', 'Email', { type: 'email', autoComplete: 'username' }) : (
          <>
            {signup && field('name', t('Your name', 'आपका नाम'), { minLength: 2, autoComplete: 'name' })}
            {field('mobile', t('Mobile number', 'मोबाइल नंबर'), { inputMode: 'numeric', pattern: '[6-9][0-9]{9}', maxLength: 10, autoComplete: 'username' })}
          </>
        )}
        {field('password', t('Password', 'पासवर्ड'), { type: 'password', minLength: signup ? 8 : undefined, autoComplete: signup ? 'new-password' : 'current-password' })}
        <ErrorNote>{error}</ErrorNote>
        <button className="btn-go w-full !py-3" disabled={busy}>{signup ? t('Sign up', 'खाता बनाएँ') : t('Log in', 'लॉग इन')}</button>
        {!admin && <button type="button" className="w-full cursor-pointer text-sm underline" onClick={() => { setSignup(!signup); setError(''); }}>{signup ? t('I already have an account', 'मेरा खाता पहले से है') : t('New farmer? Create an account', 'नए किसान? खाता बनाएँ')}</button>}
      </form>
    </div>
  );
}
