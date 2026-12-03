import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../../components/form/Alert';
import { useApiErrors } from '../../../lib/useApiErrors';
import { deleteMedia, uploadMedia } from '../api';
import type { RecipeDetail } from '../types';
import { MediaDropzone } from './MediaDropzone';

/** Adds and removes files on a saved recipe. Changes apply immediately. */
export function MediaManager({
  recipe,
  onChanged,
}: {
  recipe: RecipeDetail;
  onChanged: () => Promise<unknown>;
}) {
  const { t } = useTranslation();
  const upload = useMutation({
    mutationFn: async (files: File[]) => {
      for (const file of files) await uploadMedia(recipe.id, file);
    },
    // Refresh even after an error, because earlier files may have uploaded.
    onSettled: onChanged,
  });
  const remove = useMutation({
    mutationFn: (mediaId: string) => deleteMedia(recipe.id, mediaId),
    onSettled: onChanged,
  });
  const { formError } = useApiErrors(upload.error ?? remove.error);

  return (
    <div className="form">
      {formError && <Alert tone="error">{formError}</Alert>}
      <ul className="flex flex-wrap gap-4">
        {recipe.media.map((media, index) => (
          <li key={media.id} className="flex w-40 flex-col items-center gap-1.5">
            {media.kind === 'image' ? (
              <img src={media.url} alt="" className="h-28 w-40 rounded-2xl object-cover" />
            ) : (
              <video
                className="h-28 w-40 rounded-2xl bg-forest-dark"
                src={media.url}
                preload="metadata"
                controls
              />
            )}
            {media.kind === 'video' && <span className="badge">{t('editor.video')}</span>}
            {media.review_status === 'pending' && (
              <span className="badge">{t('moderation.recipeBadge.pending')}</span>
            )}
            <button
              type="button"
              className="link-button"
              disabled={remove.isPending}
              aria-label={t('common.removeItem', { item: String(index + 1) })}
              onClick={() => remove.mutate(media.id)}
            >
              {t('common.remove')}
            </button>
          </li>
        ))}
      </ul>
      <MediaDropzone
        disabled={upload.isPending}
        used={{
          image: recipe.media.filter((media) => media.kind === 'image').length,
          video: recipe.media.filter((media) => media.kind === 'video').length,
        }}
        onFiles={(files) => upload.mutate(files)}
      />
      {upload.isPending && <p role="status">{t('editor.uploading')}</p>}
    </div>
  );
}
