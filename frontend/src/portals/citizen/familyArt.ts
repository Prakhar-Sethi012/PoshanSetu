import adolescentArt from "../../assets/art/cat-adolescent.jpg";
import infantArt from "../../assets/art/cat-infant.jpg";
import lactatingArt from "../../assets/art/cat-lactating.jpg";
import pregnantArt from "../../assets/art/cat-pregnant.jpg";
import preschoolArt from "../../assets/art/cat-preschool.jpg";
import toddlerArt from "../../assets/art/cat-toddler.jpg";
import type { MemberCategory } from "./familyStore";

/** The picture for each kind of family member. */
export const MEMBER_ART: Record<MemberCategory, string> = {
  pregnant: pregnantArt,
  lactating: lactatingArt,
  infant: infantArt,
  toddler: toddlerArt,
  preschool: preschoolArt,
  adolescent: adolescentArt,
};
