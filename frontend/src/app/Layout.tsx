import { useTranslation } from 'react-i18next';
import { Outlet } from 'react-router';

import { Header } from '../components/Header';
import { AccountMenu } from '../features/auth/AccountMenu';
import { SystemStatus } from '../features/system-status/SystemStatus';

export function Layout() {
  const { t } = useTranslation();

  return (
    <div className="flex min-h-screen flex-col">
      <a
        href="#main"
        className="absolute top-2 left-2 z-20 -translate-y-[200%] rounded-full bg-white px-4 py-2 font-bold focus:translate-y-0 focus:shadow-lift"
      >
        {t('nav.skip')}
      </a>
      <Header accountMenu={<AccountMenu />} />
      <SystemStatus />
      <main id="main" className="flex-1 pb-6">
        <Outlet />
      </main>
    </div>
  );
}
