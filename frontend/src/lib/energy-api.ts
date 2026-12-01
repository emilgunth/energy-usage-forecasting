const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:5000";

export type HourlyLoad = { Date: string; Hour: string; kW: number };
export type QuarterLoad = { Date: string; Hour: string; "00": number; "15": number; "30": number; "45": number };

export async function fetchEnergy<T>(path: string, params: Record<string, string>, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${apiBase}${path}?${new URLSearchParams(params)}`, { signal });
  if (!response.ok) throw new Error(`Energy API returned HTTP ${response.status}`);
  return response.json();
}
