import { describe, expect, it } from "vitest";
import { shownText, translateText } from "./core/ui/autoTranslate";

const DEVANAGARI = /[ऀ-ॿ]/;

/** One English string from every portal. */
const PORTAL_STRINGS: Record<string, string[]> = {
  AWW: ["Save Today's Record", "MUAC starts at 6 months", "Yes — Has Phone", "Lying", "Standing"],
  ASHA: ["Visited today ✓", "Start visit", "Mobilized", "Issues found"],
  Doctor: ["Start Clinical Triage", "Pedal Oedema", "Mark as seen", "DPDP Restricted"],
  Supervisor: ["Schedule Physical Stock Audit", "Call Beneficiary to Verify", "Verify — Genuine", "Mark Resolved"],
  CDPO: ["Take Action", "Managed by CDPO / Block Admin"],
  DPO: ["< 5 (Protected)", "Quality Report"],
  Beneficiary: ["Take back all consent", "UIP Immunization Schedule"],
};

describe("auto translate", () => {
  it("EN -> हिं -> मर -> EN gives back exactly the same English", () => {
    for (const english of Object.values(PORTAL_STRINGS).flat()) {
      // The screen always works from the saved English, never from what it showed last.
      const hindi = shownText(english, "hi");
      const marathi = shownText(english, "mr");
      const back = shownText(english, "en");
      expect(hindi, english).toMatch(DEVANAGARI);
      expect(marathi, english).toMatch(DEVANAGARI);
      expect(back).toBe(english);
    }
  });

  it("translates every portal in Hindi and Marathi", () => {
    for (const [portal, strings] of Object.entries(PORTAL_STRINGS)) {
      for (const english of strings) {
        expect(translateText(english, "hi"), `${portal}: ${english}`).toMatch(DEVANAGARI);
        expect(translateText(english, "mr"), `${portal}: ${english}`).toMatch(DEVANAGARI);
      }
    }
  });

  it("never changes IDs, numbers or links", () => {
    for (const fixed of ["PS-SB1-CHSAMC", "AWC-SB1-001", "CASE-GDC-001", "HO-GDC-002", "SB3", "12.5", "https://example.org/a"]) {
      expect(translateText(fixed, "hi")).toBeNull();
      expect(translateText(fixed, "mr")).toBeNull();
    }
    const labelled = translateText("Centre: AWC-SB1-001", "hi") ?? "";
    expect(labelled).toContain("AWC-SB1-001");
    expect(labelled).toMatch(DEVANAGARI);
    const named = translateText("Sunita · PS-SB1-CHSAMC", "mr") ?? "";
    expect(named).toContain("PS-SB1-CHSAMC");
  });

  it("handles strings with numbers and dates", () => {
    expect(translateText("4 / 14 vaccines completed", "hi")).toBe("4 / 14 टीके पूरे");
    expect(translateText("4 / 14 vaccines completed", "mr")).toBe("4 / 14 लसी पूर्ण");
    expect(translateText("Visit 1 of 4 · Day 15 Post-Discharge", "hi")).toBe("विज़िट 1 / 4 · छुट्टी के बाद दिन 15");
    expect(translateText("In 12d", "mr")).toBe("12 दिवसांत");
    expect(translateText("10 Dec 2026", "hi")).toBe("10 दिस॰ 2026");
    expect(translateText("Next due: Pentavalent-1", "hi")).toBe("अगला बाकी: Pentavalent-1");
  });
});
