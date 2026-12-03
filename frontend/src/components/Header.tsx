import { useState, type MouseEvent, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, NavLink } from 'react-router';

import { LanguageSelect } from './LanguageSelect';

/** Account links are passed in, so this shared component does not depend on a feature. */
export function Header({ accountMenu }: { accountMenu: ReactNode }) {
  const { t } = useTranslation();
  // Only used on small screens, where the links sit behind a menu button.
  const [isOpen, setIsOpen] = useState(false);

  function closeAfterChoice(event: MouseEvent) {
    if ((event.target as Element).closest('a, button')) setIsOpen(false);
  }

  return (
    <header className="sticky top-0 z-10 border-b border-line bg-cream/90 backdrop-blur-md">
      <div className="page flex flex-wrap items-center gap-x-2 py-3 sm:gap-x-4">
        <Link
          to="/"
          className="mr-auto flex items-center gap-2 font-display text-lg font-bold text-forest-dark no-underline min-[400px]:text-xl sm:gap-2.5 sm:text-2xl"
          onClick={() => setIsOpen(false)}
        >
          <img src="/favicon.svg" alt="" width="40" height="40" className="max-[359px]:hidden" />
          <span translate="no">{t('app.name')}</span>
        </Link>
        {/* Outside the phone menu, so it can be found in any language. */}
        <LanguageSelect className="max-w-24 sm:max-w-none md:order-last" />
        <button
          type="button"
          className="grid size-11 place-items-center rounded-full bg-white text-forest shadow-soft ring-1 ring-line md:hidden"
          aria-expanded={isOpen}
          aria-controls="main-nav"
          aria-label={t('nav.menu')}
          onClick={() => setIsOpen((open) => !open)}
        >
          <svg
            viewBox="0 0 24 24"
            className="size-6 fill-none stroke-current stroke-2"
            strokeLinecap="round"
            aria-hidden="true"
          >
            <path d={isOpen ? 'M6 6l12 12M18 6 6 18' : 'M4 7h16M4 12h16M4 17h16'} />
          </svg>
        </button>
        <nav
          id="main-nav"
          className={`${isOpen ? 'flex' : 'hidden'} mt-3 w-full animate-rise flex-col gap-1 rounded-3xl bg-white p-2 shadow-lift ring-1 ring-line md:mt-0 md:flex md:w-auto md:animate-none md:flex-row md:flex-wrap md:rounded-full md:p-1.5 md:shadow-soft`}
          aria-label={t('nav.label')}
          onClick={closeAfterChoice}
        >
          <NavLink to="/" className="nav-link">
            {t('nav.home')}
          </NavLink>
          {accountMenu}
        </nav>
      </div>
    </header>
  );
}
