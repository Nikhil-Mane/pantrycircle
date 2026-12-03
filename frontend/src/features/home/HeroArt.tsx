import { useTranslation } from 'react-i18next';

/** Decorative illustration, drawn in SVG so no external images are needed. */
export function HeroArt() {
  const { t } = useTranslation();

  return (
    <div className="relative w-full max-w-md justify-self-center xl:max-w-lg" aria-hidden="true">
      <svg viewBox="0 0 400 400" className="block w-full drop-shadow-xl">
        <circle cx="200" cy="200" r="190" className="fill-sage" />
        <circle cx="200" cy="200" r="145" className="fill-white" />
        <circle cx="200" cy="200" r="118" className="fill-cream stroke-line" strokeWidth="2" />
        {/* Greens */}
        <path d="M118 214c-6-52 32-92 88-88 3 54-33 94-88 88Z" fill="#4f8a57" />
        <path
          d="M128 206l58-58"
          stroke="#dcebdd"
          strokeWidth="4"
          strokeLinecap="round"
          fill="none"
        />
        {/* Tomato */}
        <circle cx="248" cy="168" r="42" fill="#d6492f" />
        <path d="M248 134l7 14 16-3-11 12 8 13-17-6-12 11 1-17-15-8 17-3Z" fill="#2f6b46" />
        {/* Lemon slice */}
        <circle cx="236" cy="262" r="46" fill="#f2b134" />
        <circle cx="236" cy="262" r="36" fill="#fdf0c8" />
        <path
          d="M236 230v64M204 262h64M214 240l44 44M258 240l-44 44"
          stroke="#f2b134"
          strokeWidth="4"
        />
        {/* Mushroom */}
        <path d="M130 266c2-26 62-26 64 0Z" fill="#a9744f" />
        <rect x="151" y="264" width="22" height="30" rx="10" fill="#ecdcc4" />
        {/* Spices */}
        <g fill="#bc3b28">
          <circle cx="200" cy="220" r="5" />
          <circle cx="188" cy="238" r="3.5" />
          <circle cx="292" cy="220" r="4" />
        </g>
      </svg>
      <span className="absolute top-[12%] left-0 animate-float rounded-full bg-white px-4 py-2 text-sm font-bold shadow-lift">
        {t('home.chips.time')}
      </span>
      <span className="absolute top-[46%] right-0 animate-float rounded-full bg-white px-4 py-2 text-sm font-bold shadow-lift [animation-delay:-1.6s]">
        {t('home.chips.diet')}
      </span>
      <span className="absolute bottom-[6%] left-[10%] animate-float rounded-full bg-white px-4 py-2 text-sm font-bold shadow-lift [animation-delay:-3.2s]">
        {t('home.chips.pantry')}
      </span>
    </div>
  );
}
