import { useTranslation } from 'react-i18next';

import { useCurrentUser } from '../auth/useCurrentUser';
import { RecipeBrowser } from '../recipes/explore/RecipeBrowser';
import { WelcomeHero } from './WelcomeHero';

/** The one landing page: recipe search for members, a welcome for visitors. */
export function HomePage() {
  const { t } = useTranslation();
  const { data: user, isPending } = useCurrentUser();

  if (isPending) {
    return (
      <p role="status" className="message-card">
        {t('common.loading')}
      </p>
    );
  }

  return user ? <RecipeBrowser /> : <WelcomeHero />;
}
