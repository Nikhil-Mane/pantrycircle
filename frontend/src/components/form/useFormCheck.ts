import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

type FieldProblem = 'required' | 'invalid';

type Control = HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement;

const isControl = (element: unknown): element is Control =>
  element instanceof HTMLInputElement ||
  element instanceof HTMLSelectElement ||
  element instanceof HTMLTextAreaElement;

function problemOf(control: Control): FieldProblem | null {
  // Spaces alone count as empty. Unreadable input, such as letters in a number box, does not.
  if (control.required && !control.validity.badInput && !control.value.trim()) return 'required';
  return control.validity.valid ? null : 'invalid';
}

/**
 * Checks every field at once, so all problems are highlighted together, and moves
 * focus to the first one. The form needs `ref={formRef}` and `noValidate`; the rules
 * come from the inputs' own attributes.
 */
export function useFormCheck(serverError: unknown) {
  const { t } = useTranslation();
  const formRef = useRef<HTMLFormElement>(null);
  const [problems, setProblems] = useState<ReadonlyMap<string, FieldProblem>>(new Map());
  // Counts blocked submits, so focus moves only after the highlights are on screen.
  const [blockedSubmits, setBlockedSubmits] = useState(0);

  useEffect(() => {
    if (blockedSubmits > 0 || serverError) {
      formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
    }
  }, [blockedSubmits, serverError]);

  /** Returns whether the form may be sent. `alsoInvalid` adds the caller's own rules. */
  function validate(form: HTMLFormElement, alsoInvalid = false) {
    const found = new Map<string, FieldProblem>();
    for (const element of form.elements) {
      if (!isControl(element) || !element.name) continue;
      const problem = problemOf(element);
      if (problem) found.set(element.name, problem);
    }
    setProblems(found);
    const isValid = found.size === 0 && !alsoInvalid;
    if (!isValid) setBlockedSubmits((count) => count + 1);
    return isValid;
  }

  /** Updates a highlighted field while it is being corrected. */
  function recheck(event: FormEvent<HTMLFormElement>) {
    const control: unknown = event.target;
    if (!isControl(control) || !problems.has(control.name)) return;
    const next = new Map(problems);
    const problem = problemOf(control);
    if (problem) next.set(control.name, problem);
    else next.delete(control.name);
    setProblems(next);
  }

  /** The message for a field found wrong here, if it is. */
  function messageFor(field: string) {
    const problem = problems.get(field);
    if (problem === 'required') return t('fieldErrors.required');
    return problem && t([`fieldErrors.${field}`, 'fieldErrors.invalid']);
  }

  return { formRef, hasProblems: problems.size > 0, validate, recheck, messageFor };
}
