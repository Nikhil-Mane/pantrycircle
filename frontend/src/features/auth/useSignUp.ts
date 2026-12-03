import { useMutation } from '@tanstack/react-query';

import { useUploadProblem } from '../../lib/useUploadProblem';
import { register, uploadSignupPicture } from './api';
import type { Registration } from './types';

/**
 * Creates the account, then adds the picture if one was chosen. A picture that fails
 * does not undo the account; the reason is returned so the person can be told.
 */
export function useSignUp() {
  const uploadProblem = useUploadProblem();

  return useMutation({
    mutationFn: async ({ data, picture }: { data: Registration; picture: File | null }) => {
      await register(data);
      if (!picture) return { pictureProblem: null };
      try {
        await uploadSignupPicture(data.username, data.password, picture);
        return { pictureProblem: null };
      } catch (error) {
        return { pictureProblem: uploadProblem(error) };
      }
    },
  });
}
