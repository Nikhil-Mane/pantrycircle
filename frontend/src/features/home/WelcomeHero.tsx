import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { HeroArt } from './HeroArt';

/** What visitors see on the home page. Recipes need a login. */
export function WelcomeHero() {
  const { t } = useTranslation();

  return (
    <div className="page py-4 sm:py-6">
      <section className="relative isolate grid min-h-[calc(100svh-9rem)] items-center gap-10 overflow-hidden rounded-[2rem] bg-linear-to-br from-white via-butter/60 to-sage px-6 py-10 shadow-soft ring-1 ring-line sm:px-10 lg:grid-cols-[1.15fr_0.85fr] lg:px-16">
        {/* Soft colour shapes behind the text. */}
        <span
          className="absolute -top-24 -left-24 -z-10 size-72 rounded-full bg-saffron/25 blur-3xl"
          aria-hidden="true"
        />
        <span
          className="absolute right-0 -bottom-32 -z-10 size-96 rounded-full bg-tomato/10 blur-3xl"
          aria-hidden="true"
        />
        <div className="flex animate-rise flex-col items-center gap-5 text-center lg:items-start lg:text-left">
          <p className="badge bg-white shadow-soft">{t('home.eyebrow')}</p>
          <h1 className="text-4xl leading-[1.1] sm:text-6xl 2xl:text-7xl">
            {t('home.titleStart')} <em className="text-tomato">{t('home.titleHighlight')}</em>
          </h1>
          <p className="max-w-xl text-lg text-muted sm:text-xl">{t('home.subtitle')}</p>
          <div className="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
            <Link to="/login" className="button px-9 py-3.5 text-lg">
              {t('auth.login')}
            </Link>
            <Link to="/signup" className="button button--outline px-9 py-3.5 text-lg">
              {t('auth.signUp')}
            </Link>
          </div>
        </div>
        <HeroArt />
      </section>
    </div>
  );
}
