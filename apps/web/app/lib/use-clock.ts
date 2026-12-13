"use client";
import { useEffect, useState } from "react";

/** Refresh time after hydration; never read the wall clock during rendering. */
export function useClock() {
  const [now, setNow] = useState(0);
  useEffect(() => {
    const update = () => setNow(Date.now());
    const initial = setTimeout(update, 0);
    const interval = setInterval(update, 1000);
    return () => { clearTimeout(initial); clearInterval(interval); };
  }, []);
  return now;
}
