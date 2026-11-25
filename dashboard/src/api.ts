export type Status =
  "waiting" | "in_progress" | "awaiting_sign_off" | "decided";

export interface Decision {
  decision: "approve" | "decline" | "refer";
  payout: number;
  explanation: string;
  policy_section: string;
}

export interface ClaimSummary {
  claim_id: string;
  summary: string;
  claim_type: string;
  amount_claimed: number;
  status: Status;
  decision: Decision | null;
  payment: { amount: number; paid_at: string } | null;
  sign_off: {
    handler_id: string;
    handler_name: string;
    signed_at: string;
  } | null;
}

export async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`/api/${path}`);
  if (!response.ok) throw new Error(`${path}: ${String(response.status)}`);
  return (await response.json()) as T;
}
