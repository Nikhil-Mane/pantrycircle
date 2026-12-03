import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { TextField } from '../../../components/form/Field';
import { formValue } from '../../../components/form/formValue';
import { useFormCheck } from '../../../components/form/useFormCheck';
import { useApiErrors } from '../../../lib/useApiErrors';
import { checkNewPassword, type PasswordProblem } from '../checkNewPassword';
import { NameAndAgeFields } from '../NameAndAgeFields';
import { NewPasswordFields } from '../NewPasswordFields';
import { MAX_PICTURE_BYTES, OptionalSignUpFields } from '../OptionalSignUpFields';
import { readNameAndAge } from '../readNameAndAge';
import { ResendVerification } from '../ResendVerification';
import { useSignUp } from '../useSignUp';

export function SignUpPage() {
  const { t } = useTranslation();
  const [passwordProblem, setPasswordProblem] = useState<PasswordProblem>(null);
  const [isPictureTooLarge, setPictureTooLarge] = useState(false);
  const signUp = useSignUp();
  const { formError, fieldError } = useApiErrors(signUp.error);
  const { formRef, hasProblems, validate, recheck, messageFor } = useFormCheck(signUp.error);

  /** The message for one field: found here first, otherwise sent by the server. */
  const errorFor = (field: string) => messageFor(field) ?? fieldError(field);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const password = checkNewPassword(form);
    setPasswordProblem(password);
    const chosen = form.get('picture');
    const picture = chosen instanceof File && chosen.size > 0 ? chosen : null;
    const tooLarge = (picture?.size ?? 0) > MAX_PICTURE_BYTES;
    setPictureTooLarge(tooLarge);
    if (!validate(event.currentTarget, password !== null || tooLarge)) {
      signUp.reset();
      return;
    }
    signUp.mutate({
      data: {
        ...readNameAndAge(form),
        username: formValue(form, 'username'),
        email: formValue(form, 'email'),
        phone: formValue(form, 'phone'),
        password: formValue(form, 'password'),
        bio: formValue(form, 'bio'),
      },
      picture,
    });
  }

  function handleInput(event: FormEvent<HTMLFormElement>) {
    recheck(event);
    const { name } = event.target as HTMLInputElement;
    if (name === 'password' || name === 'confirm_password') setPasswordProblem(null);
    if (name === 'picture') setPictureTooLarge(false);
  }

  if (signUp.isSuccess) {
    return (
      <section className="form-card">
        <h1>{t('auth.checkEmailTitle')}</h1>
        <p>{t('auth.checkEmailText')}</p>
        {signUp.data.pictureProblem && (
          <Alert tone="error">
            {t('auth.pictureFailed', { reason: signUp.data.pictureProblem })}
          </Alert>
        )}
        <ResendVerification email={signUp.variables.data.email} />
        <p className="form-links">
          <Link to="/login">{t('auth.goToLogin')}</Link>
        </p>
      </section>
    );
  }

  // An empty box says "required" before any password rule is mentioned.
  const passwordError =
    errorFor('password') ?? (passwordProblem === 'rules' ? t('fieldErrors.password') : undefined);
  const confirmError =
    errorFor('confirm_password') ??
    (passwordProblem === 'mismatch' ? t('fieldErrors.mismatch') : undefined);
  const hasLocalProblems = hasProblems || passwordProblem !== null || isPictureTooLarge;

  return (
    <section className="form-card form-card--wide">
      <h1>{t('auth.signUpTitle')}</h1>
      <form ref={formRef} className="form" noValidate onSubmit={handleSubmit} onInput={handleInput}>
        <p>{t('auth.allRequired')}</p>
        {hasLocalProblems && <Alert tone="error">{t('fieldErrors.summary')}</Alert>}
        {formError && <Alert tone="error">{formError}</Alert>}
        <div className="form-row">
          <TextField
            label={t('auth.username')}
            hint={t('fieldErrors.username')}
            error={errorFor('username')}
            name="username"
            autoComplete="username"
            minLength={3}
            maxLength={30}
            required
          />
          <TextField
            label={t('auth.email')}
            error={errorFor('email')}
            name="email"
            type="email"
            autoComplete="email"
            maxLength={254}
            required
          />
          <TextField
            label={t('auth.phone')}
            hint={t('fieldErrors.phone')}
            error={errorFor('phone')}
            name="phone"
            type="tel"
            autoComplete="tel"
            maxLength={25}
            required
          />
        </div>
        <div className="form-row">
          <NewPasswordFields passwordError={passwordError} confirmError={confirmError} />
        </div>
        <NameAndAgeFields fieldError={errorFor} />
        <OptionalSignUpFields
          errorFor={errorFor}
          pictureError={isPictureTooLarge ? t('errors.payload_too_large') : undefined}
        />
        <button type="submit" className="button" disabled={signUp.isPending}>
          {t('auth.signUp')}
        </button>
      </form>
      <p className="form-links">
        <Link to="/login">{t('auth.haveAccount')}</Link>
      </p>
    </section>
  );
}
