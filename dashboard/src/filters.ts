import type { ClaimSummary, Decision } from "./api";

function decided(outcome: Decision["decision"]) {
  return ({ status, decision }: ClaimSummary) =>
    status === "decided" && decision?.decision === outcome;
}

function inState(state: ClaimSummary["status"]) {
  return ({ status }: ClaimSummary) => status === state;
}

/** Apart from "all", every claim matches exactly one filter. */
export const FILTERS = [
  { key: "all", label: "All claims", matches: () => true },
  { key: "waiting", label: "Waiting", matches: inState("waiting") },
  { key: "in_progress", label: "In progress", matches: inState("in_progress") },
  {
    key: "awaiting_sign_off",
    label: "Waiting for sign-off",
    matches: inState("awaiting_sign_off"),
  },
  { key: "approved", label: "Approved", matches: decided("approve") },
  { key: "declined", label: "Declined", matches: decided("decline") },
  { key: "referred", label: "Referred", matches: decided("refer") },
] satisfies {
  key: string;
  label: string;
  matches: (claim: ClaimSummary) => boolean;
}[];

export type Filter = (typeof FILTERS)[number];

/** Returns the filter named in a queue address such as "#/queue/waiting". */
export function filterFor(hash: string): Filter {
  return FILTERS.find(({ key }) => hash === `#/queue/${key}`) ?? FILTERS[0];
}
