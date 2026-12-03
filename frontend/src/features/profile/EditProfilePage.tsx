import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { useCurrentUser } from '../auth/useCurrentUser';
import { PreferencesForm } from '../preferences/PreferencesForm';
import { AvatarForm } from './AvatarForm';
import { DetailsForm } from './DetailsForm';
import { TwoFactorForm } from './TwoFactorForm';

export function EditProfilePage() {
  const { t } = useTranslation();
  const { data: user } = useCurrentUser();

  if (!user) return null;

  return (
    <>
      <section className="form-card form-card--wide">
        <h1>{t('profile.edit')}</h1>
        <Link to={`/u/${user.username}`}>{t('profile.view')}</Link>
        <AvatarForm user={user} />
      </section>
      <section className="form-card form-card--wide">
        <h2>{t('profile.details')}</h2>
        <p className="wrap-anywhere text-muted">
          {user.email} · {user.phone}
        </p>
        <DetailsForm user={user} />
      </section>
      <section className="form-card form-card--wide">
        <h2>{t('preferences.title')}</h2>
        <PreferencesForm />
      </section>
      <section className="form-card form-card--wide">
        <h2>{t('profile.twoFactor.title')}</h2>
        <TwoFactorForm user={user} />
      </section>
    </>
  );
}
