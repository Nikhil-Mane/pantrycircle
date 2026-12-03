import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import { useUploadProblem } from '../../../lib/useUploadProblem';
import { createRecipe, uploadMedia } from '../api';
import type { RecipeInput } from '../types';
import { MediaDropzone } from './MediaDropzone';
import { kindOf } from './mediaRules';
import { RecipeForm } from './RecipeForm';

export function NewRecipePage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  // One ID per form, so sending the form twice still creates one recipe.
  const [requestId] = useState(() => crypto.randomUUID());
  const [files, setFiles] = useState<File[]>([]);

  const used = {
    image: files.filter((file) => kindOf(file) === 'image').length,
    video: files.filter((file) => kindOf(file) === 'video').length,
  };
  const uploadProblem = useUploadProblem();

  const publish = useMutation({
    mutationFn: async (input: RecipeInput) => {
      const recipe = await createRecipe(input, requestId);
      const failed: string[] = [];
      // One at a time, so a single failure does not lose the other files.
      for (const file of files) {
        await uploadMedia(recipe.id, file).catch((error: unknown) =>
          failed.push(`${file.name} (${uploadProblem(error)})`),
        );
      }
      return { recipe, failed };
    },
    onSuccess: ({ recipe, failed }) => {
      void queryClient.invalidateQueries({ queryKey: ['recipes'] });
      // The recipe is saved. Failed files can be added again from the edit page.
      navigate(failed.length ? `/recipes/${recipe.id}/edit` : `/recipes/${recipe.id}`, {
        state: { failedFiles: failed },
      });
    },
  });

  return (
    <section className="form-card form-card--wide">
      <h1>{t('editor.newTitle')}</h1>
      <RecipeForm
        isSaving={publish.isPending}
        error={publish.error}
        submitLabel={t('editor.publish')}
        onSubmit={(input) => publish.mutate(input)}
      >
        <MediaDropzone
          disabled={publish.isPending}
          used={used}
          waiting={files}
          onFiles={(added) => setFiles((current) => [...current, ...added])}
        />
        {files.length > 0 && (
          <ul className="flex flex-wrap gap-2">
            {files.map((file, index) => (
              <li
                key={`${file.name}-${index}`}
                className="flex items-center gap-3 rounded-full bg-sage px-4 py-1.5 text-sm wrap-anywhere"
              >
                {file.name}
                <button
                  type="button"
                  className="link-button"
                  onClick={() => setFiles((current) => current.filter((_, i) => i !== index))}
                >
                  {t('common.remove')}
                </button>
              </li>
            ))}
          </ul>
        )}
      </RecipeForm>
    </section>
  );
}
