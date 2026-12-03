import { formValue } from '../../components/form/formValue';

export function readNameAndAge(form: FormData) {
  return {
    first_name: formValue(form, 'first_name'),
    last_name: formValue(form, 'last_name'),
    age: Number(formValue(form, 'age')),
  };
}
