"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";

const KEY = "instaply_cookie_choice_v1";

const CHANGED = "instaply-cookie-choice-changed";
function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGED, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGED, onChange);
  };
}
function getChoice() {
  try { return localStorage.getItem(KEY); } catch { return "blocked"; }
}
const serverChoice = () => "pending";

export function CookieBanner() {
  const choice = useSyncExternalStore(subscribe, getChoice, serverChoice);
  const visible = choice === null;

  const record = (choice: "accept" | "reject") => {
    try {
      localStorage.setItem(
        KEY,
        JSON.stringify({ choice, at: new Date().toISOString() })
      );
    } catch {
      /* noop */
    }
    window.dispatchEvent(new Event(CHANGED));
  };

  if (!visible) return null;

  return (
    <div className="cookie-banner" role="region" aria-label="Cookie consent">
      <div className="cookie-banner-text">
        We use essential cookies to run the site and a single first-party
        analytics cookie to understand anonymous usage. No third-party
        trackers. Read the{" "}
        <Link href="/privacy">Privacy Policy</Link> for detail.
      </div>
      <div className="cookie-banner-actions">
        <button
          type="button"
          className="cookie-banner-btn"
          onClick={() => record("reject")}
        >
          Essential only
        </button>
        <button
          type="button"
          className="cookie-banner-btn cookie-banner-btn-primary"
          onClick={() => record("accept")}
        >
          Accept all
        </button>
      </div>
    </div>
  );
}
