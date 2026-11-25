import { useEffect, useState } from "react";
import { getJson } from "./api";

interface Result<T> {
  path: string;
  data: T | null;
  failed: boolean;
}

/** Fetches a path, then again every interval unless the interval is null. */
export function usePolling<T>(path: string, interval: number | null) {
  const [result, setResult] = useState<Result<T>>({
    path,
    data: null,
    failed: false,
  });

  useEffect(() => {
    let active = true;
    const load = () => {
      getJson<T>(path)
        .then((data) => {
          if (active) setResult({ path, data, failed: false });
        })
        .catch(() => {
          if (!active) return;
          setResult((last) => ({
            path,
            data: last.path === path ? last.data : null,
            failed: true,
          }));
        });
    };
    load();
    const timer = interval === null ? undefined : setInterval(load, interval);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [path, interval]);

  return result.path === path ? result : { path, data: null, failed: false };
}
