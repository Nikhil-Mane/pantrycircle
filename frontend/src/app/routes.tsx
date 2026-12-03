import { createBrowserRouter } from 'react-router';

import { EmailRequestPage } from '../features/auth/pages/EmailRequestPage';
import { LoginPage } from '../features/auth/pages/LoginPage';
import { ResetPasswordPage } from '../features/auth/pages/ResetPasswordPage';
import { SignUpPage } from '../features/auth/pages/SignUpPage';
import { VerifyEmailPage } from '../features/auth/pages/VerifyEmailPage';
import { RequireAuth } from '../features/auth/RequireAuth';
import { HomePage } from '../features/home/HomePage';
import { ProfilePage } from '../features/profile/ProfilePage';
import { RecipePage } from '../features/recipes/detail/RecipePage';
import { ErrorFallback } from './ErrorFallback';
import { ExploreRedirect } from './ExploreRedirect';
import { Layout } from './Layout';
import { NotFoundPage } from './NotFoundPage';
import { PageLoading } from './PageLoading';

export const router = createBrowserRouter([
  {
    element: <Layout />,
    // The router catches page errors itself, so it needs its own fallback.
    errorElement: <ErrorFallback />,
    // Shown while the first page's code downloads.
    HydrateFallback: PageLoading,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'explore', element: <ExploreRedirect /> },
      { path: 'signup', element: <SignUpPage /> },
      { path: 'login', element: <LoginPage /> },
      { path: 'verify-email', element: <VerifyEmailPage /> },
      { path: 'reset-password', element: <ResetPasswordPage /> },
      // Keys reset the form when moving between the two pages.
      {
        path: 'forgot-password',
        element: <EmailRequestPage key="reset" variant="resetPassword" />,
      },
      {
        path: 'resend-verification',
        element: <EmailRequestPage key="verify" variant="verification" />,
      },
      {
        element: <RequireAuth />,
        children: [
          // "lazy" pages download their code only when someone opens them.
          {
            path: 'admin',
            lazy: async () => ({
              Component: (await import('../features/admin/AdminPage')).AdminPage,
            }),
          },
          {
            path: 'chat/:conversationId?',
            lazy: async () => ({
              Component: (await import('../features/chat/ChatPage')).ChatPage,
            }),
          },
          {
            path: 'recipes/new',
            lazy: async () => ({
              Component: (await import('../features/recipes/editor/NewRecipePage')).NewRecipePage,
            }),
          },
          { path: 'recipes/:recipeId', element: <RecipePage /> },
          {
            path: 'recipes/:recipeId/edit',
            lazy: async () => ({
              Component: (await import('../features/recipes/editor/EditRecipePage')).EditRecipePage,
            }),
          },
          { path: 'u/:username', element: <ProfilePage /> },
          {
            path: 'settings/profile',
            lazy: async () => ({
              Component: (await import('../features/profile/EditProfilePage')).EditProfilePage,
            }),
          },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]);
