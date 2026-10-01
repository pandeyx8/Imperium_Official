export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
}

export interface ReadyResponse {
  status: string;
  service: string;
  timestamp: string;
  dependencies: Record<string, string>;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function checkBackendHealth(): Promise<{
  ok: boolean;
  data?: HealthResponse;
  error?: string;
  latencyMs?: number;
}> {
  const startTime = Date.now();
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      headers: {
        "Accept": "application/json",
      },
      cache: "no-store",
    });

    const latencyMs = Date.now() - startTime;

    if (!response.ok) {
      return {
        ok: false,
        latencyMs,
        error: `HTTP error: ${response.status} ${response.statusText}`,
      };
    }

    const data: HealthResponse = await response.json();
    return {
      ok: true,
      latencyMs,
      data,
    };
  } catch (err: unknown) {
    const latencyMs = Date.now() - startTime;
    const message = err instanceof Error ? err.message : "Failed to connect to backend server";
    return {
      ok: false,
      latencyMs,
      error: message,
    };
  }
}
