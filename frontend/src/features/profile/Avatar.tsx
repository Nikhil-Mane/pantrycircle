import { useTranslation } from 'react-i18next';

import type { PublicProfile } from '../auth/types';

export function Avatar({ profile }: { profile: PublicProfile }) {
  const { t } = useTranslation();

  if (!profile.avatar_url) {
    return (
      <span
        className="grid size-32 shrink-0 place-items-center rounded-full border-4 border-saffron bg-forest font-display text-6xl text-white shadow-lift"
        aria-hidden="true"
      >
        {profile.first_name.charAt(0).toUpperCase()}
      </span>
    );
  }
  return (
    <img
      className="size-32 shrink-0 rounded-full border-4 border-saffron bg-white object-cover shadow-lift"
      src={profile.avatar_url}
      alt={t('profile.pictureOf', { name: profile.username })}
      width="128"
      height="128"
    />
  );
}
