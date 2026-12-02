import { Link } from 'react-router-dom'
import {
  PhoneCall, ScanHeart, Scan, ScanLine,
  Bone, Activity, HeartPulse, Headset,
  Clock, ArrowRight, ShieldCheck, MapPin
} from 'lucide-react'

const services = [
  { name: 'IRM', icon: Scan, description: 'Imagerie par résonance magnétique.' },
  { name: 'Scanner', icon: ScanLine, description: 'Imagerie tomodensitométrique.' },
  { name: 'Radiographie', icon: Bone, description: 'Imagerie conventionnelle.' },
  { name: 'Échographie', icon: Activity, description: 'Imagerie par ultrasons.' },
  { name: 'Mammographie', icon: HeartPulse, description: 'Imagerie mammaire.' },
  { name: 'Accueil vocal', icon: Headset, description: 'Informations et rendez-vous.' }
]

export default function HomePage() {
  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-slate-100">
        <nav className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-5 px-6 py-5">
          <Link to="/" className="flex items-center gap-3">
            <div className="rounded-xl bg-teal-700 p-3 text-white">
              <ScanHeart size={28} />
            </div>
            <div>
              <div className="text-2xl font-bold text-teal-800">imago santé.</div>
              <div className="text-xs text-slate-500">Centre d'imagerie médicale</div>
            </div>
          </Link>

          <div className="flex flex-wrap items-center gap-6 text-sm font-medium">
            <a href="#accueil">Accueil</a>
            <a href="#examens">Nos examens</a>
            <a href="#contact">Contact</a>
            <Link to="/appel" className="flex items-center gap-2 rounded-lg bg-teal-700 px-5 py-3 text-white">
              <PhoneCall size={17} /> Appeler
            </Link>
          </div>
        </nav>
      </header>

      <main>
        <section id="accueil" className="bg-gradient-to-br from-teal-50 via-white to-slate-50">
          <div className="mx-auto grid max-w-7xl items-center gap-12 px-6 py-20 lg:grid-cols-2">
            <div>
              <p className="mb-6 text-sm font-semibold tracking-widest text-teal-700">
                L'IMAGERIE MÉDICALE À VOTRE ÉCOUTE
              </p>

              <h1 className="text-5xl font-bold leading-tight text-slate-800 lg:text-7xl">
                Votre santé,<br />
                <span className="text-teal-700">notre priorité.</span>
              </h1>

              <p className="mt-6 max-w-xl text-lg leading-relaxed text-slate-600">
                Prenez rendez-vous ou obtenez des informations
                en échangeant naturellement avec notre assistant vocal.
              </p>

              <Link to="/appel" className="mt-8 inline-flex items-center gap-3 rounded-xl bg-teal-700 px-7 py-4 text-lg font-semibold text-white hover:bg-teal-800">
                <PhoneCall size={23} />
                Appeler le centre
                <ArrowRight size={20} />
              </Link>

              <div className="mt-8 flex flex-wrap gap-6 text-sm text-slate-600">
                <span className="flex items-center gap-2">
                  <ShieldCheck className="text-teal-700" size={20} />
                  Confirmation obligatoire
                </span>
                <span className="flex items-center gap-2">
                  <Headset className="text-teal-700" size={20} />
                  Assistance humaine
                </span>
              </div>
            </div>

            <div className="relative overflow-hidden rounded-3xl bg-teal-900 p-10 text-white">
              <div className="absolute -right-20 -top-20 h-64 w-64 rounded-full border border-white/20" />
              <div className="absolute -bottom-32 -left-20 h-96 w-96 rounded-full border border-white/20" />

              <div className="relative flex min-h-80 flex-col items-center justify-center text-center">
                <div className="mb-7 rounded-full bg-white/10 p-9">
                  <PhoneCall size={65} strokeWidth={1.4} />
                </div>

                <h2 className="text-3xl font-semibold">Un appel suffit.</h2>
                <p className="mt-4 max-w-xs text-teal-100">
                  Parlez, choisissez votre examen et confirmez votre rendez-vous.
                </p>

                <div className="mt-7 flex h-12 items-center gap-1.5">
                  {[12,24,18,40,30,48,22,36,48,28,40,18,24,12].map((height, i) => (
                    <span key={i} className="w-1.5 rounded-full bg-teal-200" style={{height}} />
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="examens" className="mx-auto max-w-7xl px-6 py-20">
          <p className="text-center text-sm font-semibold tracking-widest text-teal-700">
            NOS SPÉCIALITÉS
          </p>
          <h2 className="mt-3 text-center text-4xl font-bold text-slate-800">
            Nos services d'imagerie
          </h2>

          <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {services.map(({name, icon: Icon, description}) => (
              <article key={name} className="rounded-2xl border border-slate-200 p-7 transition hover:border-teal-500 hover:shadow-lg">
                <div className="mb-5 inline-flex rounded-xl bg-teal-50 p-4 text-teal-700">
                  <Icon size={30} />
                </div>
                <h3 className="text-xl font-bold">{name}</h3>
                <p className="mt-2 text-slate-500">{description}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="contact" className="bg-slate-50 px-6 py-14">
          <div className="mx-auto grid max-w-7xl gap-8 md:grid-cols-2">
            <div className="flex gap-4">
              <Clock className="text-teal-700" size={30} />
              <div>
                <h3 className="text-xl font-semibold">Horaires du centre</h3>
                <p className="mt-2 text-slate-600">Lundi - Vendredi : 08h00 - 18h00</p>
                <p className="text-slate-600">Samedi : 08h00 - 12h00</p>
              </div>
            </div>
            <div className="flex gap-4">
              <MapPin className="text-teal-700" size={30} />
              <div>
                <h3 className="text-xl font-semibold">Notre centre</h3>
                <p className="mt-2 text-slate-600">Tunis, Tunisie</p>

              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="bg-slate-900 px-6 py-8 text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap justify-between gap-4">
          <div>
            <p className="text-xl font-bold">imago santé.</p>
            <p className="mt-2 text-sm text-slate-400">Centre d'imagerie médicale</p>
          </div>
          <p className="text-sm text-slate-400">Imago Santé - Tous droits réservés</p>
        </div>
      </footer>
    </div>
  )
}
