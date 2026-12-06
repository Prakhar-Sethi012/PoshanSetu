import { useSettings } from "../core/settings/SettingsContext";

/**
 * People's names in Devanagari for Hindi and Marathi. Names are written the same way in both;
 * any word not listed stays as typed.
 */
const DEVANAGARI: Record<string, string> = {
  "Dr.": "डॉ.",
  Sunanda: "सुनंदा",
  Meshram: "मेश्राम",
  Lata: "लता",
  Gedam: "गेडाम",
  Priyanka: "प्रियंका",
  Patil: "पाटील",
  Anil: "अनिल",
  Kumre: "कुमरे",
  Rajesh: "राजेश",
  Wankhede: "वानखेडे",
  Meera: "मीरा",
  Deshmukh: "देशमुख",
  Sunita: "सुनीता",
  Rekha: "रेखा",
  Kiran: "किरण",
  Aarav: "आरव",
  Pooja: "पूजा",
  Madavi: "मडावी",
  Anvi: "अन्वी",
  Ramesh: "रमेश",
  Tara: "तारा",
  Vivaan: "विवान",
  Ananya: "अनन्या",
  Shanti: "शांती",
  Gawande: "गावंडे",
  Atram: "आत्राम",
  Usendi: "उसेंडी",
  Pendam: "पेंदाम",
  Korami: "कोरामी",
  Naitam: "नैताम",
  Tekam: "टेकाम",
  Uikey: "उईके",
  Savita: "सविता",
  Kavita: "कविता",
  Meena: "मीना",
};

/** The name in the chosen language's script; English keeps the name as it is. */
export function localName(name: string, language: string): string {
  if (language !== "hi" && language !== "mr") return name;
  return name
    .split(" ")
    .map((word) => DEVANAGARI[word] ?? word)
    .join(" ");
}

export function useLocalName(): (name: string) => string {
  const { language } = useSettings();
  return (name: string) => localName(name, language);
}
