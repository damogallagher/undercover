import { type SyntheticEvent, useState } from "react";
import { type Handler, postJson } from "./api";
import { money } from "./format";
import { usePolling } from "./usePolling";

export function SignOff({
  claimId,
  payout,
}: Readonly<{ claimId: string; payout: number }>) {
  const { data } = usePolling<Handler[]>("handlers", null);
  const [handlerId, setHandlerId] = useState("");
  const [sending, setSending] = useState(false);
  const [refusal, setRefusal] = useState("");

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    setSending(true);
    setRefusal("");
    postJson(`claims/${claimId}/sign-off`, { handler_id: handlerId }).catch(
      (error: unknown) => {
        setRefusal(error instanceof Error ? error.message : String(error));
        setSending(false);
      },
    );
  }

  return (
    <form onSubmit={submit}>
      <p>
        This payout needs a handler&apos;s sign-off. Signing off pays{" "}
        {money(payout)}.
      </p>
      <label>
        Handler{" "}
        <select
          value={handlerId}
          onChange={(event) => {
            setHandlerId(event.target.value);
          }}
        >
          <option value="">Choose your name</option>
          {data
            ?.filter((handler) => handler.can_approve_over_limit)
            .map((handler) => (
              <option key={handler.handler_id} value={handler.handler_id}>
                {handler.name}
              </option>
            ))}
        </select>
      </label>{" "}
      <button type="submit" disabled={!handlerId || sending}>
        Sign off
      </button>
      {refusal ? (
        <p className="alert" role="alert">
          {refusal}
        </p>
      ) : null}
    </form>
  );
}
