import { type APIRequestContext, expect, test } from "@playwright/test";

/** Calls the same operations the agent uses, so no test calls a model. */
function agent(request: APIRequestContext, claimId: string) {
  const post = (action: string, data?: object) =>
    request.post(`/api/claims/${claimId}/${action}`, data ? { data } : {});
  return {
    start: () => post("start"),
    step: (text: string) => post("steps", { kind: "message", text }),
    approve: (payout: number) =>
      post("decision", {
        decision: "approve",
        payout,
        explanation: "The loss is covered. The documents support it.",
        policy_section: "5. Baggage and Personal Effects",
      }),
    pay: (amount: number) => post("payment", { amount }),
  };
}

test("a claim goes from waiting to decided", async ({ page, request }) => {
  const claim = agent(request, "CLM-1004");
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1004" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "CLM-1004",
  );
  await expect(page.getByText("Waiting", { exact: true })).toBeVisible();

  await claim.start();
  await claim.step("Reading the claim");
  await expect(page.getByText("In progress")).toBeVisible();
  await expect(page.getByText("Reading the claim")).toBeVisible();

  await claim.approve(186);
  await claim.pay(186);
  await claim.step("Approved and paid");
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
  await expect(page.getByText("Paid $186.00")).toBeVisible();
  await expect(page.getByText("Approved and paid")).toBeVisible();
});

test("a large payout waits for sign-off", async ({ page, request }) => {
  const claim = agent(request, "CLM-1003");
  await claim.start();
  await claim.approve(1200);
  expect((await claim.pay(1200)).status()).toBe(409);

  await page.goto("/#/claims/CLM-1003");
  await expect(page.getByText("Waiting for sign-off")).toBeVisible();
  await expect(page.getByText("Not paid")).toBeVisible();

  await page.getByLabel("Handler").selectOption({ label: "Dana Whitfield" });
  await page.getByRole("button", { name: "Sign off" }).click();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
  await expect(page.getByText("Paid $1,200.00")).toBeVisible();
  await expect(page.getByText("Dana Whitfield")).toBeVisible();
});
