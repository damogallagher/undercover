import { Loading } from "./Loading";
import { usePolling } from "./usePolling";

export function Instructions() {
  const { data, failed } = usePolling<{ content: string }>(
    "instructions",
    null,
  );

  return (
    <>
      <h1>Agent instructions</h1>
      <p>
        Read only. These are the instructions the UnderCover Agent works to.
      </p>
      {data ? (
        <pre className="panel instructions">{data.content}</pre>
      ) : (
        <Loading failed={failed} />
      )}
    </>
  );
}
