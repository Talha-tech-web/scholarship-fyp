/**
 * API client configuration and HTTP transport helper for FastAPI integration.
 */

export interface ApiClientConfig {
  baseUrl: string;
}

export function getApiClientConfig(): ApiClientConfig {
  return {
    baseUrl:
      process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "http://localhost:8000",
  };
}

export class ServiceNotConnectedError extends Error {
  constructor(serviceName: string, operation: string) {
    super(
      `${serviceName}.${operation} is not connected to the backend API in the Phase 1 foundation.`
    );
    this.name = "ServiceNotConnectedError";
  }
}

export class ApiError extends Error {
  status: number;
  errorCode: string;

  constructor(status: number, errorCode: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const { baseUrl } = getApiClientConfig();
  const normalizedBase = baseUrl.replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  const response = await fetch(`${normalizedBase}${normalizedPath}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers ?? {}),
    },
  });

  if (!response.ok) {
    let errorCode = "http_error";
    let message = `Request failed with status ${response.status}`;
    try {
      const payload = (await response.json()) as {
        error_code?: string;
        message?: string;
        detail?: string;
      };
      if (payload.error_code) errorCode = payload.error_code;
      if (payload.message) message = payload.message;
      else if (payload.detail) message = payload.detail;
    } catch {
      // Ignore JSON parse errors on non-JSON error responses
    }
    throw new ApiError(response.status, errorCode, message);
  }

  return (await response.json()) as T;
}
