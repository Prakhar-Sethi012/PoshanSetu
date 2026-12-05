/** Help topics: each screen opens the help written for it. Steps live in common.json under helptopic.<topic>. */
export const HELP_STEPS: Record<string, number> = {
  start: 4,
  login: 4,
  reset: 3,
  home: 4,
  beneficiaries: 4,
  add: 5,
  daily: 4,
  ration: 3,
  growth: 4,
  visits: 3,
  child: 3,
  measure: 4,
  pregnant: 3,
  profile: 4,
  settings: 3,
  cases: 3,
  officer: 3,
  family: 3,
  general: 3,
  childids: 4,
  mobile: 4,
  address: 3,
};

/** Which help topic belongs to a screen. */
export function helpTopic(pathname: string, role?: string): string {
  const frontline = role === "AWW" || role === "ASHA";
  const rules: Array<[RegExp, string]> = [
    [/^\/$/, "start"],
    [/^\/login/, "login"],
    [/^\/reset-password/, "reset"],
    [/^\/family/, "family"],
    [/^\/beneficiaries\/add/, "add"],
    [/^\/(beneficiaries|migration|move-to-lactating|category-changes|service-end)/, "beneficiaries"],
    [/^\/(daily-track)/, "daily"],
    [/^\/asha\/ration-cosign/, "ration"],
    [/^\/asha\/visit/, "visits"],
    [/^\/asha\/vhsnd/, "pregnant"],
    [/^\/asha\/(home|referrals)/, "cases"],
    [/^\/doctor/, "officer"],
    [/^\/ration/, "ration"],
    [/^\/growth/, "growth"],
    [/^\/(visits|home-visit)|^\/cases\/[^/]+\/visit/, "visits"],
    [/^\/child\/[^/]+\/measure/, "measure"],
    [/^\/child\//, "child"],
    [/^\/(pregnant|newborn)/, "pregnant"],
    [/^\/profile\/mobile/, "mobile"],
    [/^\/profile\/address/, "address"],
    [/^\/child-ids/, "childids"],
    [/^\/profile/, "profile"],
    [/^\/settings/, "settings"],
    [/^\/(worklist|cases|outbox)/, "cases"],
  ];
  for (const [pattern, topic] of rules) if (pattern.test(pathname)) return topic;
  if (pathname === "/home") return role === "AWW" ? "home" : role === "ASHA" ? "cases" : "officer";
  return frontline || !role ? "general" : "officer";
}

const visited: string[] = [];

/** Called on every page change so the back arrow knows where the user came from. */
export function rememberPath(path: string, kind: "PUSH" | "POP" | "REPLACE") {
  if (kind === "REPLACE" && visited.length > 0) {
    visited[visited.length - 1] = path;
    // A replace that lands on the page before it would leave the same page twice in a row.
    if (visited[visited.length - 2] === path) visited.pop();
  }
  else if (kind === "POP" && visited[visited.length - 2] === path) visited.pop();
  else if (visited[visited.length - 1] !== path) visited.push(path);
  if (visited.length > 50) visited.shift();
}

/** The page shown before this one, or null on the first page. */
export function previousPath(): string | null {
  return visited.length > 1 ? visited[visited.length - 2] : null;
}
