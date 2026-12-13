"use client";
import { useEffect } from "react";

/** Schedule initial I/O after commit; cancel Strict Mode's discarded mount. */
export function useInitialLoad(load: () => Promise<void>) {
  useEffect(() => {
    const start = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(start);
  }, [load]);
}
