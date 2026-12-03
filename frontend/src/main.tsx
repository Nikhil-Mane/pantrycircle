import '@fontsource-variable/manrope';
import '@fontsource-variable/playfair-display';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import './styles/index.css';

import { App } from './app/App';
import { i18nReady } from './i18n';

const rootElement = document.getElementById('root');
if (!rootElement) {
  throw new Error('Root element not found');
}

// If a translation fails to download, the page still appears, in English.
void i18nReady.finally(() => {
  createRoot(rootElement).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
});
