import { useSettings } from "../core/settings/SettingsContext";
import { localName } from "./nameScript";

export { localName };

export function useLocalName(): (name: string) => string {
  const { language } = useSettings();
  return (name: string) => localName(name, language);
}
