import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link, useParams } from 'react-router';

import { Alert } from '../../components/form/Alert';
import { Unavailable } from '../../components/Unavailable';
import { isNotFound } from '../../lib/apiClient';
import { useApiErrors } from '../../lib/useApiErrors';
import { useCurrentUser } from '../auth/useCurrentUser';
import { MessageButton } from '../chat/MessageButton';
import { RecipeSlider } from '../recipes/RecipeSlider';
import { SubscriptionPanel } from '../subscriptions/SubscriptionPanel';
import { fetchProfile } from './api';
import { Avatar } from './Avatar';

export function ProfilePage() {
  const { t } = useTranslation();
  const { username = '' } = useParams();
  const { data: currentUser } = useCurrentUser();
  const profile = useQuery({
    queryKey: ['profile', username],
    queryFn: ({ signal }) => fetchProfile(username, signal),
  });
  const { formError } = useApiErrors(profile.error);

  if (profile.isPending) {
    return (
      <p className="message-card" role="status">
        {t('common.loading')}
      </p>
    );
  }
  if (isNotFound(profile.error)) {
    return (
      <div className="message-card">
        <Unavailable title={t('unavailable.profileTitle')} text={t('unavailable.profileText')}>
          <Link to="/" className="button">
            {t('notFound.backHome')}
          </Link>
        </Unavailable>
      </div>
    );
  }
  if (profile.isError) {
    return (
      <div className="message-card">
        <Alert tone="error">{formError}</Alert>
      </div>
    );
  }

  const { data } = profile;
  const isOwn = currentUser?.username === data.username;

  return (
    <>
      <section className="page py-4 sm:py-6">
        <div className="overflow-hidden rounded-[2rem] bg-white shadow-soft ring-1 ring-line">
          <div className="h-28 bg-linear-to-r from-forest-dark via-forest to-saffron sm:h-36" />
          <div className="-mt-16 flex flex-col items-center gap-3 px-4 pb-8 text-center">
            <Avatar profile={data} />
            <h1>
              {data.first_name} {data.last_name}
            </h1>
            <p className="wrap-anywhere text-muted">@{data.username}</p>
            <p>{t('profile.ageValue', { age: data.age })}</p>
            <SubscriptionPanel username={data.username} canSubscribe={!isOwn} />
            <p className="max-w-2xl wrap-anywhere whitespace-pre-line">
              {data.bio || t('profile.noBio')}
            </p>
            {isOwn ? (
              <Link to="/settings/profile" className="button">
                {t('profile.edit')}
              </Link>
            ) : (
              <MessageButton username={data.username} />
            )}
          </div>
        </div>
      </section>
      <RecipeSlider
        title={t('recipe.uploaded')}
        filters={{ creator: data.username }}
        emptyText={t('recipe.noneYet')}
      />
      {/* Saved recipes are private, so only the owner sees them. */}
      {isOwn && (
        <RecipeSlider
          title={t('social.savedRecipes')}
          filters={{ saved: 'true' }}
          emptyText={t('social.noSaved')}
          inverted
        />
      )}
    </>
  );
}
