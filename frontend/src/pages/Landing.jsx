import { CloudSun, Droplets, Leaf, ShieldAlert, Sprout, Tractor, UserCog } from 'lucide-react';
import { Link } from 'react-router-dom';
import Scene from '../components/Scene';
import { useLang } from '../context/Lang';

export default function Landing() {
  const { t, toggle, lang } = useLang();
  const features = [
    [CloudSun, t('Weather intelligence', 'मौसम की जानकारी'), t('7-day forecast and 90-day history for your farm.', 'आपके खेत का 7 दिन का अनुमान और 90 दिन का इतिहास।')],
    [Sprout, t('Soil health', 'मिट्टी की सेहत'), t('Upload your report and check every value.', 'रिपोर्ट डालें और हर मान समझें।')],
    [Leaf, t('Leaf screening', 'पत्ती की जाँच'), t('A preliminary check, with uncertainty shown.', 'शुरुआती जाँच, अनिश्चितता के साथ।')],
    [ShieldAlert, t('Farm risk', 'खेत के जोखिम'), t('Six risk types from written rules.', 'लिखे हुए नियमों से छह तरह के जोखिम।')],
  ];
  return (
    <div>
      <header className="landing-scene relative flex min-h-screen flex-col overflow-hidden bg-[radial-gradient(circle_at_90%_5%,#f7dcae_0,transparent_30%),linear-gradient(160deg,#102b40,#4d7388_55%,#16323f_88%,#0a1c26)]">
        <Scene />
        <nav className="relative z-10 flex items-center justify-between gap-3 px-[5vw] py-5">
          <strong className="flex items-center gap-2 text-lg"><Sprout size={20} className="text-leaf" />KrishiRakshak AI</strong>
          <div className="flex gap-2">
            <button className="btn" onClick={toggle}>{lang === 'en' ? 'हिन्दी' : 'English'}</button>
            <Link className="btn" to="/admin/login"><UserCog size={15} />Admin</Link>
          </div>
        </nav>
        <div className="relative z-10 max-w-2xl px-[5vw] pt-[12vh]">
          <h1 className="text-4xl font-extrabold leading-tight sm:text-6xl">{t('Know your farm', 'अपने खेत को जानिए')}<br />{t('before trouble', 'दिक्कत बढ़ने')}<br /><span className="text-leaf">{t('grows.', 'से पहले।')}</span></h1>
          <p className="mt-5 max-w-md text-[#dbe8e8]">{t('Weather, soil and crop details together: what to check, why and when.', 'मौसम, मिट्टी और फसल की जानकारी साथ में: क्या जाँचें, क्यों और कब।')}</p>
          <Link className="btn-go mt-7 !px-6 !py-3" to="/farmer/login"><Tractor size={18} />{t('Farmer login', 'किसान लॉगिन')}</Link>
        </div>
        <div className="glass relative z-10 mx-[5vw] mt-auto mb-7 grid grid-cols-2 gap-4 p-5 lg:grid-cols-4">
          {features.map(([Icon, title, body]) => (
            <div key={title} className="flex gap-3"><Icon className="shrink-0 text-leaf" /><div><b className="text-sm">{title}</b><p className="text-xs text-soft">{body}</p></div></div>
          ))}
        </div>
      </header>
      <section className="mx-auto grid max-w-5xl items-center gap-8 px-5 py-16 md:grid-cols-2">
        <img src="/img/plant.jpg" alt="" className="max-h-96 w-full rounded-3xl object-cover" />
        <div>
          <h2 className="flex items-center gap-2 text-3xl font-extrabold"><Droplets className="text-leaf" />{t('Explains, does not guess', 'समझाता है, अटकल नहीं')}</h2>
          <p className="mt-4 text-soft">{t('Every concern shows what was observed, which source it came from, what is missing and what to check next. It supports your decision and does not replace an agriculture expert.', 'हर चिंता के साथ दिखता है कि क्या देखा गया, जानकारी कहाँ से आई, क्या अधूरा है और आगे क्या जाँचें। यह फैसले में मदद करता है, कृषि विशेषज्ञ की जगह नहीं लेता।')}</p>
        </div>
      </section>
    </div>
  );
}
