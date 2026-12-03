import type { ReactNode } from 'react';

/** Explains that something is gone, and offers a way onwards. */
export function Unavailable({
  title,
  text,
  children,
}: {
  title: string;
  text: string;
  children: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-3 text-center" role="status">
      <span
        className="grid size-16 place-items-center rounded-full bg-peach text-3xl"
        aria-hidden="true"
      >
        🚫
      </span>
      <h2>{title}</h2>
      <p className="max-w-md text-muted">{text}</p>
      <div className="mt-2">{children}</div>
    </div>
  );
}
