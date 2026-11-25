import { ClaimPage } from "./ClaimPage";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";
import { useHash } from "./useHash";

function Page({ hash }: Readonly<{ hash: string }>) {
  if (hash === "#/instructions") return <Instructions />;
  const claimId = /^#\/claims\/([\w-]+)$/.exec(hash)?.[1];
  return claimId ? <ClaimPage key={claimId} claimId={claimId} /> : <Queue />;
}

export function App() {
  const hash = useHash();
  const instructions = hash === "#/instructions";

  return (
    <>
      <header>
        <p className="brand">UnderCover</p>
        <nav>
          <a href="#/" aria-current={instructions ? undefined : "page"}>
            Queue
          </a>
          <a
            href="#/instructions"
            aria-current={instructions ? "page" : undefined}
          >
            Agent instructions
          </a>
        </nav>
      </header>
      <main>
        <Page hash={hash} />
      </main>
    </>
  );
}
