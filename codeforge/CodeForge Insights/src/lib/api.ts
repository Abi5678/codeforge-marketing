export const API_URL =
  (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { signal });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return (await res.json()) as T;
}

export type Funnel = {
  prospected: number;
  contacted: number;
  replied: number;
  won: number;
  built: number;
  conversion?: Record<string, number>;
};

export type PnL = {
  earned: number;
  spent: number;
  net: number;
  mode: "live" | "mock";
};

export type EventItem = {
  ts?: string | number;
  timestamp?: string | number;
  lead_id?: string;
  stage?: string;
  action?: string;
  payload?: Record<string, unknown>;
};

export type Lead = {
  lead_id: string;
  company?: string;
  score?: number;
  stage?: string;
  last_action?: string;
  outreach_count?: number;
};

export type BuiltApp = {
  lead_id: string;
  price_usd?: number;
  tests_passed?: number;
  app_dir?: string;
  ts?: string | number;
  company?: string;
  payload?: Record<string, unknown>;
};
