import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RouterProvider } from 'react-router';

import { ChatConnectionProvider } from '../features/chat/ChatConnectionProvider';
import { ErrorBoundary } from './ErrorBoundary';
import { router } from './routes';

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30_000 } },
});

export function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ChatConnectionProvider>
          <RouterProvider router={router} />
        </ChatConnectionProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
