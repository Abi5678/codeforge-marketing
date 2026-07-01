import { useEffect, useRef, useState, useCallback } from "react";
import { apiGet } from "./api";

export function usePoll<T>(path: string | null, intervalMs = 5000) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [loading, setLoading] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const tickRef = useRef(0);

  const fetchOnce = useCallback(
    async (signal?: AbortSignal) => {
      if (!path) return;
      try {
        const json = await apiGet<T>(path, signal);
        setData(json);
        setError(null);
        setLastUpdated(new Date());
      } catch (e) {
        if ((e as Error).name === "AbortError") return;
        setError(e as Error);
      } finally {
        setLoading(false);
      }
    },
    [path],
  );

  useEffect(() => {
    const controller = new AbortController();
    fetchOnce(controller.signal);
    const id = setInterval(() => {
      tickRef.current += 1;
      fetchOnce();
    }, intervalMs);
    return () => {
      controller.abort();
      clearInterval(id);
    };
  }, [fetchOnce, intervalMs]);

  return { data, error, loading, lastUpdated, refresh: () => fetchOnce() };
}
