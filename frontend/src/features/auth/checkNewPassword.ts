import { formValue } from '../../components/form/formValue';
import { isValidPassword } from './passwordRules';

export type PasswordProblem = 'rules' | 'mismatch' | null;

export function checkNewPassword(form: FormData): PasswordProblem {
  const password = formValue(form, 'password');
  if (!isValidPassword(password)) return 'rules';
  return password === formValue(form, 'confirm_password') ? null : 'mismatch';
}
