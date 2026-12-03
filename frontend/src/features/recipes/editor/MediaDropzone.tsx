import { useState, type DragEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { chooseFiles, IMAGE_TYPES, VIDEO_TYPE, type MediaCounts } from './mediaRules';

/** Drag files here, or use the file picker with a mouse or keyboard. */
export function MediaDropzone({
  disabled,
  used,
  waiting = [],
  onFiles,
}: {
  disabled?: boolean;
  /** How many photos and videos the recipe already has or is about to get. */
  used: MediaCounts;
  /** Files chosen but not uploaded yet. */
  waiting?: File[];
  onFiles: (files: File[]) => void;
}) {
  const { t } = useTranslation();
  const [isOver, setIsOver] = useState(false);
  const [turnedAway, setTurnedAway] = useState<string[]>([]);

  function take(list: FileList | null) {
    const { accepted, unsupported, overLimit } = chooseFiles(Array.from(list ?? []), used, waiting);
    const messages = [];
    if (unsupported.length) {
      messages.push(t('editor.rejected', { files: unsupported.join(', ') }));
    }
    if (overLimit.length) {
      messages.push(t('editor.overLimit', { files: overLimit.join(', ') }));
    }
    setTurnedAway(messages);
    if (accepted.length) onFiles(accepted);
  }

  function handleDrop(event: DragEvent) {
    event.preventDefault();
    setIsOver(false);
    if (!disabled) take(event.dataTransfer.files);
  }

  return (
    <div>
      <label
        className={`flex cursor-pointer flex-col items-center gap-2 rounded-3xl border-2 border-dashed border-forest px-4 py-8 text-center transition hover:bg-sage/50 ${
          isOver ? 'bg-sage' : 'bg-cream'
        }`}
        onDragOver={(event) => {
          event.preventDefault();
          setIsOver(true);
        }}
        onDragLeave={() => setIsOver(false)}
        onDrop={handleDrop}
      >
        <strong>{t('editor.dropTitle')}</strong>
        <span>{t('editor.dropHint')}</span>
        <input
          className="max-w-full text-sm file:mr-3 file:rounded-full file:border-0 file:bg-forest file:px-4 file:py-2 file:font-bold file:text-white"
          type="file"
          multiple
          disabled={disabled}
          accept={[...IMAGE_TYPES, VIDEO_TYPE].join(',')}
          onChange={(event) => {
            take(event.target.files);
            event.target.value = '';
          }}
        />
      </label>
      {turnedAway.map((message) => (
        <p key={message} className="field__error" role="alert">
          {message}
        </p>
      ))}
    </div>
  );
}
