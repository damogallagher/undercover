import { useState } from "react";
import type { Claim } from "./api";
import { ClaimRecords } from "./ClaimRecords";
import { DecisionPanel } from "./DecisionPanel";
import { Loading } from "./Loading";
import { StatusChip } from "./StatusChip";
import { Steps } from "./Steps";
import { usePolling } from "./usePolling";

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const [working, setWorking] = useState(false);
  const { data, failed } = usePolling<Claim>(
    `claims/${claimId}`,
    working ? 1000 : 2000,
  );
  const inProgress = data?.status === "in_progress";
  if (data && inProgress !== working) setWorking(inProgress);

  return (
    <>
      <h1>
        <span className="mono">{claimId}</span>
        {data ? ` ${data.summary}` : null}
      </h1>
      {data ? <StatusChip status={data.status} /> : null}
      {failed || !data ? <Loading failed={failed} /> : null}
      {data ? (
        <div className="columns">
          <div>
            <ClaimRecords claim={data} />
          </div>
          <div>
            <DecisionPanel claim={data} />
            <Steps claimId={claimId} working={working} />
          </div>
        </div>
      ) : null}
    </>
  );
}
