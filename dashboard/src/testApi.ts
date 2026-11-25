import { vi } from "vitest";
import type { ClaimSummary } from "./api";

export const waiting: ClaimSummary = {
  claim_id: "CLM-1001",
  summary: "Flight home canceled",
  claim_type: "trip_delay",
  amount_claimed: 1250,
  status: "waiting",
  decision: null,
  payment: null,
  sign_off: null,
};

/** Replaces fetch with a stub that answers from a table of API paths. */
export function stubApi(replies: Record<string, unknown>) {
  const fetch = vi.fn((url: string) => {
    const path = url.replace("/api/", "");
    const status = path in replies ? 200 : 404;
    return Promise.resolve(
      new Response(JSON.stringify(replies[path] ?? null), { status }),
    );
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}
