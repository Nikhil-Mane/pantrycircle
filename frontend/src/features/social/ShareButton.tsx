import { useState } from 'react';
import { useTranslation } from 'react-i18next';

/** Uses the device's share menu, then the clipboard, then shows the link to copy by hand. */
export function ShareButton({ title, path }: { title: string; path: string }) {
  const { t } = useTranslation();
  const [state, setState] = useState<'idle' | 'copied' | 'manual'>('idle');
  const url = new URL(path, window.location.origin).toString();

  async function share() {
    try {
      if (navigator.share) {
        await navigator.share({ title, url });
        return;
      }
      await navigator.clipboard.writeText(url);
      setState('copied');
    } catch (error) {
      // Closing the share menu is not a failure.
      if (!(error instanceof DOMException && error.name === 'AbortError')) setState('manual');
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" className="chip-button" onClick={share}>
        {t('social.share')}
      </button>
      {state === 'copied' && <span role="status">{t('social.linkCopied')}</span>}
      {state === 'manual' && (
        <input
          className="input max-w-80"
          readOnly
          value={url}
          aria-label={t('social.copyThisLink')}
          onFocus={(event) => event.target.select()}
        />
      )}
    </div>
  );
}
