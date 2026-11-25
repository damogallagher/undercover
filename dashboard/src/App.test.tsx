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
  const row = () => screen.getAllByRole("row")[1]?.textContent;
  expect(row()).toContain("Waiting");
  replies.claims = [{ ...waiting, status: "in_progress" }];
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(row()).toContain("In progress");
});

it("counts each group and shows only the one chosen", async () => {
  const outcome = (decision: string) => ({
    status: "decided",
    decision: { decision, payout: 0, explanation: "A.", policy_section: "3." },
  });
  stubApi({
    claims: [
      waiting,
      { ...waiting, claim_id: "CLM-1002", status: "in_progress" },
      { ...waiting, claim_id: "CLM-1003", status: "awaiting_sign_off" },
      { ...waiting, claim_id: "CLM-1004", ...outcome("approve") },
      { ...waiting, claim_id: "CLM-1005", ...outcome("decline") },
      { ...waiting, claim_id: "CLM-1006", ...outcome("refer") },
    ],
  });
  render(<App />);
  await screen.findAllByRole("row");
  const card = (name: string) => screen.getByRole("link", { name });
  expect(card("6 All claims").getAttribute("aria-current")).toBe("true");
  for (const [name, claimId] of [
    ["1 Waiting", "CLM-1001"],
    ["1 In progress", "CLM-1002"],
    ["1 Waiting for sign-off", "CLM-1003"],
    ["1 Approved", "CLM-1004"],
    ["1 Declined", "CLM-1005"],
    ["1 Referred", "CLM-1006"],
  ] as const) {
    await act(async () => {
      window.location.hash = card(name).getAttribute("href") ?? "";
      window.dispatchEvent(new HashChangeEvent("hashchange"));
      await Promise.resolve();
    });
    const rows = await screen.findAllByRole("row");
    expect(rows).toHaveLength(2);
    expect(rows[1]?.textContent).toContain(claimId);
    expect(card(name).getAttribute("aria-current")).toBe("true");
  }
});

it("says when a group has no claims", async () => {
  stubApi({ claims: [waiting] });
  window.location.hash = "#/queue/declined";
  render(<App />);
  expect(await screen.findByText("No claims in this group.")).toBeDefined();
  expect(screen.queryByRole("table")).toBeNull();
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
