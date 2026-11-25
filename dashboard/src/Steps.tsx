import type { Step } from "./api";
import { usePolling } from "./usePolling";

const KINDS: Record<Step["kind"], string> = {
  tool_call: "Tool call",
  tool_result: "Result",
  message: "Agent",
};

export function Steps({
  claimId,
  working,
}: Readonly<{ claimId: string; working: boolean }>) {
  // Keeps refreshing after the decision: payment and summary steps follow it.
  const { data } = usePolling<Step[]>(
    `claims/${claimId}/steps`,
    working ? 1000 : 2000,
  );

  return (
    <section className="panel" aria-labelledby="steps">
      <h2 id="steps">Agent steps</h2>
      {data?.length ? (
        <ol>
          {data.map((step) => (
            <li key={step.step_id}>
              <strong>{KINDS[step.kind]}</strong>
              <pre>{step.text}</pre>
            </li>
          ))}
        </ol>
      ) : (
        <p>No steps yet.</p>
      )}
    </section>
  );
}
