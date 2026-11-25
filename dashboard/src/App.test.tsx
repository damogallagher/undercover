import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import { stubApi, waiting } from "./testApi";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  window.location.hash = "";
});

it("shows the queue with where each claim stands", async () => {
  const decision = {
    decision: "approve",
    payout: 1200,
    explanation: "Covered. Within limits.",
    policy_section: "3. Trip Delay",
  };
  stubApi({
    claims: [
      waiting,
      {
        ...waiting,
        claim_id: "CLM-1002",
        status: "awaiting_sign_off",
        decision,
      },
      {
        ...waiting,
        claim_id: "CLM-1003",
        status: "decided",
        decision,
        payment: { amount: 1200, paid_at: "2026-11-25T10:00:00+00:00" },
      },
      {
        ...waiting,
        claim_id: "CLM-1004",
        status: "decided",
        decision: { ...decision, decision: "refer", payout: 0 },
      },
    ],
  });
  render(<App />);
  const rows = await screen.findAllByRole("row");
  expect(rows[1]?.textContent).toContain("$1,250.00Waiting");
  expect(rows[2]?.textContent).toContain(
    "Waiting for sign-offApprove $1,200.00Not paid",
  );
  expect(rows[3]?.textContent).toContain("DecidedApprove $1,200.00Paid");
  expect(rows[4]?.textContent).toContain("DecidedRefer");
});

it("refreshes the queue", async () => {
  vi.useFakeTimers();
  const replies = { claims: [waiting] };
  stubApi(replies);
  render(<App />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(screen.getByText("Waiting")).toBeDefined();
  replies.claims = [{ ...waiting, status: "in_progress" }];
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(screen.getByText("In progress")).toBeDefined();
});

it("says when the backend is not responding", async () => {
  stubApi({});
  render(<App />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "backend is running",
  );
});

it("shows the instructions, read only", async () => {
  stubApi({ instructions: { content: "You are the UnderCover Agent." } });
  window.location.hash = "#/instructions";
  render(<App />);
  expect(
    await screen.findByText("You are the UnderCover Agent."),
  ).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
});
