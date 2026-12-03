import { apiClient } from "../../../api/client";
import type { CaseListResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { useLoad } from "../../../core/ui/request";
import { fetchChild } from "../ChildPages";
import { matchesTab } from "../people";
import type { CategoryId } from "./categories";
import { childCategory, toDateKey } from "./dates";
import { readWomen } from "./women";

/**
 * How many people each group's list shows, so a card's number always matches its list:
 * children are counted the same way the child lists are built, women and girls from this phone's list.
 */
export function useCategoryCounts(): { counts: Partial<Record<CategoryId, number>>; total: number | null } {
  const principal = usePrincipal();
  const women = readWomen(principal);
  const [children] = useLoad(`${principal.user_id}:category-counts`, async () => {
    const cases = await apiClient.get<CaseListResponse>("/api/v1/cases?limit=200");
    const open = new Set(cases.items.filter((item) => matchesTab(item, "all")).map((item) => item.pseudonym_id));
    const today = toDateKey(new Date());
    const groups = await Promise.all(
      [...open].map(async (pid) => childCategory((await fetchChild(encodeURIComponent(pid))).dob, today)),
    );
    return groups;
  });
  const counts: Partial<Record<CategoryId, number>> = {
    pregnant: women.filter((item) => item.category === "pregnant").length,
    lactating: women.filter((item) => item.category === "lactating").length,
    adolescent: women.filter((item) => item.category === "adolescent").length,
  };
  if (children.state === "ok") {
    for (const id of ["infant", "toddler", "preschool"] as const) {
      counts[id] = children.data.filter((group) => group === id).length;
    }
  }
  const total =
    children.state === "ok" ? Object.values(counts).reduce((sum, value) => sum + (value ?? 0), 0) : null;
  return { counts, total };
}
