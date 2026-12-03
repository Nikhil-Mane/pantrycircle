/** The visible star. Screen readers learn it from the control's `required` attribute. */
export function RequiredMark() {
  return (
    <span className="required-mark" aria-hidden="true">
      {' *'}
    </span>
  );
}
