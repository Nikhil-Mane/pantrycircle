import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { NavLink } from 'react-router';

import { ChatNavLink } from '../chat/ChatNavLink';
import { logout } from './api';
import { useCurrentUser } from './useCurrentUser';

/** Header links that depend on whether someone is signed in. */
export function AccountMenu() {
  const { t } = useTranslation();
  const { data: user, isPending } = useCurrentUser();
  const signOut = useMutation({
    mutationFn: logout,
    // A full page load clears all private data held in memory.
    onSuccess: () => window.location.assign('/'),
  });

  if (isPending) return null;

  if (!user) {
    return (
      <>
        <NavLink to="/login" className="nav-link">
          {t('auth.login')}
        </NavLink>
        <NavLink to="/signup" className="nav-link">
          {t('auth.signUp')}
        </NavLink>
      </>
    );
  }

  return (
    <>
      <NavLink to="/recipes/new" className="nav-link">
        {t('nav.addRecipe')}
      </NavLink>
      <ChatNavLink />
      {user.is_admin && (
        <NavLink to="/admin" className="nav-link">
          {t('nav.admin')}
        </NavLink>
      )}
      <NavLink to={`/u/${user.username}`} className="nav-link">
        {user.username}
      </NavLink>
      <button
        type="button"
        className="nav-link"
        disabled={signOut.isPending}
        onClick={() => signOut.mutate()}
      >
        {signOut.isError ? t('auth.logoutRetry') : t('auth.logout')}
      </button>
    </>
  );
}
