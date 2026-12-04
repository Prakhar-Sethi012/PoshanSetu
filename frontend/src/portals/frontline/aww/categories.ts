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

/** The groups; each card's number comes from its own list (see counts.ts). */
export const CATEGORIES: Array<{ id: CategoryId; art: string }> = [
  { id: "pregnant", art: pregnantArt },
  { id: "lactating", art: lactatingArt },
  { id: "infant", art: infantArt },
  { id: "toddler", art: toddlerArt },
  { id: "preschool", art: preschoolArt },
  { id: "adolescent", art: adolescentArt },
];
