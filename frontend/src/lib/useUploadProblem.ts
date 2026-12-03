import { useTranslation } from 'react-i18next';

import { ApiError } from './apiClient';

/** Says why one file did not upload, using the server's reason when it gave one. */
export function useUploadProblem() {
  const { t } = useTranslation();

  return (error: unknown) => {
    const apiError = error instanceof ApiError ? error : null;
    return (
      apiError?.fieldErrors[0]?.message ??
      t([`errors.${apiError?.code ?? 'unknown_error'}`, 'errors.unknown_error'])
    );
  };
}
