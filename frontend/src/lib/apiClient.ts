const API_BASE_PATH = '/api/v1';
const REQUEST_TIMEOUT_MS = 20_000;
// The server rejects state-changing requests without this header.
const CSRF_HEADER = { 'X-PantryCircle-CSRF': '1' };

export interface FieldError {
  field: string;
  message: string;
}

interface Problem {
  code?: string;
  errors?: FieldError[];
}

/** Error carrying the stable code and request ID from the API's Problem Details response. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly fieldErrors: FieldError[],
    readonly requestId: string | null,
  ) {
    super(`API request failed: ${status} ${code}`);
    this.name = 'ApiError';
  }
}

/** The thing asked for is missing, or hidden from this person. */
export const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404;

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  /** A plain object is sent as JSON; FormData is sent as a file upload. */
  body?: object | FormData;
  signal?: AbortSignal;
  /** Large uploads need longer than the default. */
  timeoutMs?: number;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, signal, timeoutMs = REQUEST_TIMEOUT_MS } = options;
  const isForm = body instanceof FormData;
  const timeout = AbortSignal.timeout(timeoutMs);

  const response = await fetch(`${API_BASE_PATH}${path}`, {
    method,
    headers: {
      Accept: 'application/json',
      ...(method === 'GET' ? {} : CSRF_HEADER),
      // The browser sets the content type for file uploads itself.
      ...(body && !isForm ? { 'Content-Type': 'application/json' } : {}),
    },
    body: isForm ? body : body && JSON.stringify(body),
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });

  if (!response.ok) {
    // A proxy may answer with a non-JSON body, so parsing is allowed to fail.
    const problem = (await response.json().catch(() => null)) as Problem | null;
    throw new ApiError(
      response.status,
      problem?.code ?? 'unknown_error',
      problem?.errors ?? [],
      response.headers.get('X-Request-ID'),
    );
  }

  return (await response.json()) as T;
}
