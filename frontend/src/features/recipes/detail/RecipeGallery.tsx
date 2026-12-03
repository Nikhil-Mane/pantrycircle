import { useTranslation } from 'react-i18next';

import type { RecipeDetail } from '../types';

export function RecipeGallery({ recipe }: { recipe: RecipeDetail }) {
  const { t } = useTranslation();

  if (recipe.media.length === 0) return null;

  return (
    <ul className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,22rem),1fr))] gap-4">
      {recipe.media.map((media, index) => (
        <li key={media.id} className="only:w-full only:max-w-3xl only:justify-self-center">
          {media.kind === 'image' ? (
            <img
              className="aspect-4/3 max-h-112 w-full rounded-3xl bg-forest-dark object-cover shadow-soft"
              src={media.url}
              alt={t('recipe.photoOf', { title: recipe.title, number: index + 1 })}
              loading="lazy"
            />
          ) : (
            <figure className="flex flex-col items-start gap-2">
              <video
                className="aspect-4/3 max-h-112 w-full rounded-3xl bg-forest-dark shadow-soft"
                src={media.url}
                controls
                preload="metadata"
                aria-label={recipe.title}
              />
              {media.review_status === 'pending' && (
                <figcaption className="badge">{t('recipe.videoPending')}</figcaption>
              )}
            </figure>
          )}
        </li>
      ))}
    </ul>
  );
}
