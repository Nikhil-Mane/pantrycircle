import { formValue } from '../../components/form/formValue';
import { readNameAndAge } from '../auth/readNameAndAge';
import type { Gender } from '../auth/types';

export function readProfileForm(form: FormData) {
  return {
    ...readNameAndAge(form),
    gender: (formValue(form, 'gender') || null) as Gender | null,
    bio: formValue(form, 'bio'),
  };
}
