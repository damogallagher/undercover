import type { ClaimSummary } from "./api";
import { type Filter, FILTERS } from "./filters";

export function FilterCards({
  claims,
  selected,
}: Readonly<{ claims: ClaimSummary[]; selected: Filter }>) {
  return (
    <nav className="filters" aria-label="Filter claims">
      {FILTERS.map(({ key, label, matches }) => (
        <a
          key={key}
          className={`filter filter-${key}`}
          href={key === "all" ? "#/" : `#/queue/${key}`}
          aria-current={key === selected.key ? "true" : undefined}
        >
          <span className="count">{claims.filter(matches).length}</span>{" "}
          <span>{label}</span>
        </a>
      ))}
    </nav>
  );
}
