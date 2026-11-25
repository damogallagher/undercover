import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "./App";
import type { Claim, Decision } from "./api";
import { stubApi, waiting } from "./testApi";

const claim: Claim = {
  ...waiting,
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  submitted_on: "2026-06-24",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  story: "My flight home was canceled.",
  items: [{ description: "Hotel", category: "accommodation", amount: 245 }],
  documents: [{ name: "Hotel receipt", type: "receipt", content: "Paid." }],
};

const decision: Decision = {
  decision: "approve",
  payout: 1200,
  explanation: "The delay is covered. The receipts add up.",
  policy_section: "3. Trip Delay",
};

const records = {
  "policies/POL-2001": {
    policy_id: "POL-2001",
    plan: "premium",
    add_ons: [],
    purchased_on: "2026-04-22",
    sold_through: "Meridian Air checkout",
    trip: {
      destination: "Rome, Italy",
      departs_on: "2026-06-10",
      returns_on: "2026-06-18",
      trip_cost: 3100,
    },
    travelers: ["Maya Patel"],
  },
  "customers/CUS-3001/claims": [
    {
      claim_id: "CLM-0412",
      filed_on: "2024-08-19",
      claim_type: "baggage_delay",
      summary: "Bag arrived late",
      outcome: "approved",
      amount_paid: 140,
    },
  ],
  handlers: [
    { handler_id: "HND-01", name: "Dana", can_approve_over_limit: true },
    { handler_id: "HND-02", name: "Sam", can_approve_over_limit: false },
  ],
};

async function tick(time = 0) {
  await act(() => vi.advanceTimersByTimeAsync(time));
}

async function open(replies: Record<string, unknown>) {
  const fetch = stubApi({
    ...records,
    "claims/CLM-1001/steps": [],
    ...replies,
  });
  render(<App />);
  await tick();
  await tick();
  return fetch;
}

const text = () => document.body.textContent;

beforeEach(() => {
  vi.useFakeTimers();
  window.location.hash = "#/claims/CLM-1001";
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  window.location.hash = "";
});

it("shows a waiting claim in full", async () => {
  await open({ "claims/CLM-1001": claim });
  for (const part of [
    "My flight home was canceled.",
    "$245.00",
    "Hotel receipt",
    "Maya Patel",
    "Bag arrived late",
    "No decision yet.",
    "No steps yet.",
  ]) {
    expect(text()).toContain(part);
  }
});

it("adds steps while the claim is in progress", async () => {
  const replies = {
    "claims/CLM-1001": { ...claim, status: "in_progress" },
    "claims/CLM-1001/steps": [] as unknown[],
  };
  await open({ ...replies });
  stubApi({
    ...records,
    ...replies,
    "claims/CLM-1001/steps": [
      { step_id: 1, kind: "tool_call", text: "get_claim {}" },
    ],
  });
  await tick(1000);
  expect(text()).toContain("Tool callget_claim {}");
});

it("signs off a claim that is waiting", async () => {
  const held = { ...claim, status: "awaiting_sign_off", decision };
  const fetch = await open({
    "claims/CLM-1001": held,
    "claims/CLM-1001/sign-off": {},
  });
  expect(text()).toContain("Not paid");
  expect(screen.queryByRole("option", { name: "Sam" })).toBeNull();
  const button = screen.getByRole<HTMLButtonElement>("button");
  expect(button.disabled).toBe(true);
  fireEvent.change(screen.getByRole("combobox"), {
    target: { value: "HND-01" },
  });
  fireEvent.click(button);
  await tick();
  expect(fetch).toHaveBeenCalledWith(
    "/api/claims/CLM-1001/sign-off",
    expect.objectContaining({ body: '{"handler_id":"HND-01"}' }),
  );
});

it("shows why a sign-off was refused", async () => {
  const held = { ...claim, status: "awaiting_sign_off", decision };
  const fetch = await open({ "claims/CLM-1001": held });
  fetch.mockResolvedValueOnce(
    new Response('{"detail":"Not waiting"}', { status: 409 }),
  );
  fireEvent.change(screen.getByRole("combobox"), {
    target: { value: "HND-01" },
  });
  fireEvent.click(screen.getByRole("button"));
  await tick();
  expect(screen.getByRole("alert").textContent).toBe("Not waiting");
});

it("shows a decided claim with its payment and sign-off", async () => {
  await open({
    "claims/CLM-1001": {
      ...claim,
      status: "decided",
      decision,
      payment: { amount: 1200, paid_at: "2026-11-25T10:00:00+00:00" },
      sign_off: {
        handler_id: "HND-01",
        handler_name: "Dana",
        signed_at: "2026-11-25T10:00:00+00:00",
      },
    },
  });
  expect(text()).toContain("Paid $1,200.00");
  expect(text()).toContain("Signed off byDana");
  expect(text()).toContain(decision.explanation);
  expect(text()).toContain("3. Trip Delay");
  expect(screen.queryByRole("button")).toBeNull();
});
