import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate } from 'react-router';

import { LoginCodeForm } from '../LoginCodeForm';
import { LoginForm } from '../LoginForm';
import type { LoginResult } from '../types';
import { useSetCurrentUser } from '../useCurrentUser';

export function LoginPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const setCurrentUser = useSetCurrentUser();
  const [challengeId, setChallengeId] = useState<string | null>(null);

  function handleResult({ user, two_factor_challenge_id }: LoginResult) {
    if (user) {
      setCurrentUser(user);
      const from = (location.state as { from?: string } | null)?.from;
      navigate(from ?? '/', { replace: true });
    } else {
      setChallengeId(two_factor_challenge_id);
    }
  }

  return (
    <section className="form-card">
      <h1>{challengeId ? t('auth.codeTitle') : t('auth.loginTitle')}</h1>
      {/* The code field appears only for accounts with two-factor login turned on. */}
      {challengeId ? (
        <LoginCodeForm
          challengeId={challengeId}
          onResult={handleResult}
          onRestart={() => setChallengeId(null)}
        />
      ) : (
        <LoginForm onResult={handleResult} />
      )}
    </section>
  );
}
