import { useState, type InputHTMLAttributes } from 'react';
import { useTranslation } from 'react-i18next';

import { FieldFrame, type BaseProps } from './Field';

/** A password box with an eye button that shows or hides what was typed. */
export function PasswordField({
  label,
  hint,
  error,
  ...input
}: BaseProps & Omit<InputHTMLAttributes<HTMLInputElement>, 'type'>) {
  const { t } = useTranslation();
  const [isShown, setIsShown] = useState(false);

  return (
    <FieldFrame label={label} hint={hint} error={error} required={input.required}>
      {(props) => (
        <div className="password-box">
          <input
            {...input}
            {...props}
            type={isShown ? 'text' : 'password'}
            autoCapitalize="none"
            spellCheck={false}
          />
          <button
            type="button"
            className="password-box__toggle"
            aria-label={t(isShown ? 'auth.hidePassword' : 'auth.showPassword', { field: label })}
            aria-controls={props.id}
            onClick={() => setIsShown((shown) => !shown)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
              <circle cx="12" cy="12" r="3" />
              {isShown && <path d="M4 20 20 4" />}
            </svg>
          </button>
        </div>
      )}
    </FieldFrame>
  );
}
