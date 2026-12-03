import adolescentArt from "../../../assets/art/cat-adolescent.jpg";
import infantArt from "../../../assets/art/cat-infant.jpg";
import lactatingArt from "../../../assets/art/cat-lactating.jpg";
import pregnantArt from "../../../assets/art/cat-pregnant.jpg";
import preschoolArt from "../../../assets/art/cat-preschool.jpg";
import toddlerArt from "../../../assets/art/cat-toddler.jpg";

export type CategoryId =
  | "pregnant"
  | "lactating"
  | "infant"
  | "toddler"
  | "preschool"
  | "adolescent";

/** Demo counts: the backend has no endpoint that lists or counts beneficiaries. */
export const CATEGORIES: Array<{ id: CategoryId; demoCount: number; art: string }> = [
  { id: "pregnant", demoCount: 14, art: pregnantArt },
  { id: "lactating", demoCount: 11, art: lactatingArt },
  { id: "infant", demoCount: 9, art: infantArt },
  { id: "toddler", demoCount: 32, art: toddlerArt },
  { id: "preschool", demoCount: 28, art: preschoolArt },
  { id: "adolescent", demoCount: 19, art: adolescentArt },
];

export const WOMEN_CATEGORIES: CategoryId[] = ["pregnant", "lactating", "adolescent"];

/** Women and girls are counted from this phone's list; children use the centre's count. */
export function categoryCount(id: CategoryId, women: Array<{ category: string }>): number {
  if (WOMEN_CATEGORIES.includes(id)) return women.filter((item) => item.category === id).length;
  return CATEGORIES.find((item) => item.id === id)?.demoCount ?? 0;
}

export function categoryTotal(women: Array<{ category: string }>): number {
  return CATEGORIES.reduce((sum, item) => sum + categoryCount(item.id, women), 0);
}
