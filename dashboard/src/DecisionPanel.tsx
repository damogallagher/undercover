import type { Claim } from "./api";
import { label, money } from "./format";
import { SignOff } from "./SignOff";

function paymentText({ payment }: Claim): string {
  return payment ? `Paid ${money(payment.amount)}` : "Not paid";
}

export function DecisionPanel({ claim }: Readonly<{ claim: Claim }>) {
  const { decision, sign_off: signOff } = claim;

  return (
    <section className="panel" aria-labelledby="decision">
      <h2 id="decision">Decision</h2>
      {decision ? (
        <>
          <dl>
            <dt>Decision</dt>
            <dd>{label(decision.decision)}</dd>
            <dt>Payout</dt>
            <dd className="mono">{money(decision.payout)}</dd>
            <dt>Policy section</dt>
            <dd>{decision.policy_section}</dd>
            {decision.decision === "approve" ? (
              <>
                <dt>Payment</dt>
                <dd>{paymentText(claim)}</dd>
              </>
            ) : null}
            {signOff ? (
              <>
                <dt>Signed off by</dt>
                <dd>{signOff.handler_name}</dd>
              </>
            ) : null}
          </dl>
          <p>{decision.explanation}</p>
          {claim.status === "awaiting_sign_off" ? (
            <SignOff claimId={claim.claim_id} payout={decision.payout} />
          ) : null}
        </>
      ) : (
        <p>No decision yet.</p>
      )}
    </section>
  );
}
