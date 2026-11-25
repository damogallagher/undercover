import { Instructions } from "./Instructions";
import { Queue } from "./Queue";
import { useHash } from "./useHash";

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
      <main>{instructions ? <Instructions /> : <Queue />}</main>
    </>
  );
}
