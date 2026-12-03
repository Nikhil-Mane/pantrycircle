import { useTranslation } from 'react-i18next';

import { ApiError } from './apiClient';

/** Turns API errors into translated messages, for the whole form and for single fields. */
export function useApiErrors(error: unknown) {
  const { t } = useTranslation();
  const apiError = error instanceof ApiError ? error : null;
  // Some messages name the values at fault, such as ingredients that do not fit a diet.
  const items = apiError?.fieldErrors.map((item) => item.message).join('; ') ?? '';

  const formError = error
    ? t([`errors.${apiError?.code ?? 'unknown_error'}`, 'errors.unknown_error'], { items })
    : null;

  const fieldError = (field: string): string | undefined => {
    if (!apiError?.fieldErrors.some((item) => item.field.split('.').pop() === field)) {
      return undefined;
    }
    return apiError.code === 'conflict'
      ? t('fieldErrors.taken')
      : t([`fieldErrors.${field}`, 'fieldErrors.invalid']);
  };

  return { formError, fieldError };
}
