import type { Claim, HistoryEntry, Policy } from "./api";
import { label, money } from "./format";
import { Loading } from "./Loading";
import { usePolling } from "./usePolling";

function ClaimDetails({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <section className="panel scroll" aria-labelledby="claim">
      <h2 id="claim">Claim</h2>
      <dl>
        <dt>Type</dt>
        <dd>{label(claim.claim_type)}</dd>
        <dt>Submitted</dt>
        <dd className="mono">{claim.submitted_on}</dd>
        <dt>Incident</dt>
        <dd>
          <span className="mono">{claim.incident_date}</span>,{" "}
          {claim.incident_location}
        </dd>
      </dl>
      <p>{claim.story}</p>
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Category</th>
            <th className="number">Amount</th>
          </tr>
        </thead>
        <tbody>
          {claim.items.map((item) => (
            <tr key={item.description}>
              <td>{item.description}</td>
              <td>{label(item.category)}</td>
              <td className="mono number">{money(item.amount)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th colSpan={2}>Total claimed</th>
            <td className="mono number">{money(claim.amount_claimed)}</td>
          </tr>
        </tfoot>
      </table>
    </section>
  );
}

function Documents({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <section className="panel" aria-labelledby="documents">
      <h2 id="documents">Documents</h2>
      {claim.documents.map((document) => (
        <article key={document.name}>
          <h3>{document.name}</h3>
          <p>{document.content}</p>
        </article>
      ))}
    </section>
  );
}

function PolicyPanel({ policyId }: Readonly<{ policyId: string }>) {
  const { data, failed } = usePolling<Policy>(`policies/${policyId}`, null);

  return (
    <section className="panel" aria-labelledby="policy">
      <h2 id="policy">Policy</h2>
      {data ? (
        <dl>
          <dt>Policy</dt>
          <dd className="mono">{data.policy_id}</dd>
          <dt>Plan</dt>
          <dd>{label(data.plan)}</dd>
          <dt>Add-ons</dt>
          <dd>{data.add_ons.map(label).join(", ") || "None"}</dd>
          <dt>Bought</dt>
          <dd>
            <span className="mono">{data.purchased_on}</span>,{" "}
            {data.sold_through}
          </dd>
          <dt>Trip</dt>
          <dd>
            {data.trip.destination},{" "}
            <span className="mono">
              {data.trip.departs_on} to {data.trip.returns_on}
            </span>
          </dd>
          <dt>Trip cost</dt>
          <dd className="mono">{money(data.trip.trip_cost)}</dd>
          <dt>Travelers</dt>
          <dd>{data.travelers.join(", ")}</dd>
        </dl>
      ) : (
        <Loading failed={failed} />
      )}
    </section>
  );
}

function History({ claim }: Readonly<{ claim: Claim }>) {
  const { data, failed } = usePolling<HistoryEntry[]>(
    `customers/${claim.customer_id}/claims`,
    null,
  );
  const others = data?.filter((entry) => entry.claim_id !== claim.claim_id);

  return (
    <section className="panel scroll" aria-labelledby="history">
      <h2 id="history">Claim history</h2>
      {others?.length === 0 ? <p>No other claims.</p> : null}
      {others?.length ? (
        <table>
          <thead>
            <tr>
              <th>Claim</th>
              <th>Filed</th>
              <th>Summary</th>
              <th>Outcome</th>
              <th className="number">Paid</th>
            </tr>
          </thead>
          <tbody>
            {others.map((entry) => (
              <tr key={entry.claim_id}>
                <td className="mono">{entry.claim_id}</td>
                <td className="mono">{entry.filed_on}</td>
                <td>{entry.summary}</td>
                <td>{label(entry.outcome)}</td>
                <td className="mono number">{money(entry.amount_paid)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
      {data ? null : <Loading failed={failed} />}
    </section>
  );
}

export function ClaimRecords({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <ClaimDetails claim={claim} />
      <Documents claim={claim} />
      <PolicyPanel policyId={claim.policy_id} />
      <History claim={claim} />
    </>
  );
}
