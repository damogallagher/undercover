import type { ClaimSummary } from "./api";
import { FilterCards } from "./FilterCards";
import type { Filter } from "./filters";
import { label, money } from "./format";
import { Loading } from "./Loading";
import { StatusChip } from "./StatusChip";
import { usePolling } from "./usePolling";

function decisionText({ decision }: ClaimSummary): string {
  if (!decision) return "None yet";
  const name = label(decision.decision);
  return decision.decision === "approve"
    ? `${name} ${money(decision.payout)}`
    : name;
}

function paymentText({ decision, payment }: ClaimSummary): string {
  if (payment) return "Paid";
  return decision?.decision === "approve" ? "Not paid" : "";
}

export function Queue({ filter }: Readonly<{ filter: Filter }>) {
  const { data, failed } = usePolling<ClaimSummary[]>("claims", 2000);
  const shown = data?.filter(filter.matches);

  return (
    <>
      <h1>Claims queue</h1>
      {failed || !data ? <Loading failed={failed} /> : null}
      {data ? <FilterCards claims={data} selected={filter} /> : null}
      {shown?.length === 0 ? (
        <p className="panel">No claims in this group.</p>
      ) : null}
      {shown?.length ? (
        <div className="panel scroll">
          <table>
            <thead>
              <tr>
                <th>Claim</th>
                <th>Summary</th>
                <th>Type</th>
                <th className="number">Claimed</th>
                <th>State</th>
                <th>Decision</th>
                <th>Payment</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((claim) => (
                <tr key={claim.claim_id}>
                  <td className="mono">
                    <a href={`#/claims/${claim.claim_id}`}>{claim.claim_id}</a>
                  </td>
                  <td>{claim.summary}</td>
                  <td>{label(claim.claim_type)}</td>
                  <td className="mono number">{money(claim.amount_claimed)}</td>
                  <td>
                    <StatusChip status={claim.status} />
                  </td>
                  <td>{decisionText(claim)}</td>
                  <td>{paymentText(claim)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </>
  );
}
