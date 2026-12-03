// Mirrors the server rules, to give feedback early. The server remains the authority.
export const MIN_PASSWORD_LENGTH = 9;
export const MAX_PASSWORD_LENGTH = 128;
const FORBIDDEN_CHARACTERS = /[\s<>"'`\\]/;

export function isValidPassword(password: string): boolean {
  return (
    password.length >= MIN_PASSWORD_LENGTH &&
    password.length <= MAX_PASSWORD_LENGTH &&
    !FORBIDDEN_CHARACTERS.test(password)
  );
}
