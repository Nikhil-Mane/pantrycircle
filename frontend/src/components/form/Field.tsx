import {
  useId,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from 'react';

import { RequiredMark } from './RequiredMark';

export interface BaseProps {
  label: string;
  hint?: string;
  error?: string;
}

interface ControlProps {
  id: string;
  'aria-invalid': boolean;
  'aria-describedby': string | undefined;
}

export function FieldFrame({
  label,
  hint,
  error,
  required,
  children,
}: BaseProps & { required?: boolean; children: (props: ControlProps) => ReactNode }) {
  const id = useId();
  const errorId = `${id}-error`;
  const hintId = `${id}-hint`;
  // The hint stays beside an error, unless the error already says the same thing.
  const showHint = Boolean(hint) && hint !== error;
  const noteIds = [error && errorId, showHint && hintId].filter(Boolean).join(' ');

  return (
    <div className="field">
      <label htmlFor={id}>
        {label}
        {required && <RequiredMark />}
      </label>
      {children({
        id,
        'aria-invalid': Boolean(error),
        'aria-describedby': noteIds || undefined,
      })}
      {error && (
        <p id={errorId} className="field__error">
          {error}
        </p>
      )}
      {showHint && (
        <p id={hintId} className="field__hint">
          {hint}
        </p>
      )}
    </div>
  );
}

export function TextField({
  label,
  hint,
  error,
  ...input
}: BaseProps & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <FieldFrame label={label} hint={hint} error={error} required={input.required}>
      {(props) => <input {...input} {...props} />}
    </FieldFrame>
  );
}

export function TextAreaField({
  label,
  hint,
  error,
  ...textarea
}: BaseProps & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <FieldFrame label={label} hint={hint} error={error} required={textarea.required}>
      {(props) => <textarea {...textarea} {...props} />}
    </FieldFrame>
  );
}

export function SelectField({
  label,
  hint,
  error,
  ...select
}: BaseProps & SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <FieldFrame label={label} hint={hint} error={error} required={select.required}>
      {(props) => <select {...select} {...props} />}
    </FieldFrame>
  );
}
