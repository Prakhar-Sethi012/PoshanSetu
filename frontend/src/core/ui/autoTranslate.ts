import i18n from "../../i18n";
import { DEVANAGARI } from "../../i18n/nameScript";
import { STITCH_WORDS, WORD_PATTERNS } from "../../i18n/stitchWords";

/*
 * Shows any English text that is still on screen in Hindi or Marathi, using the shared word list.
 * It only changes what is shown: form values and saved data are never touched. When the language
 * goes back to English, every changed text gets its English back.
 */

const ATTRIBUTES = ["placeholder", "aria-label", "title", "alt"] as const;
const LATIN_WORD = /[A-Za-z][A-Za-z.]*/g;
const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "INPUT", "CODE"]);
/** System identifiers that must always stay exactly as they are (PS-…, AWC-…, CASE-…, SB1…). */
const ID_SOURCE = String.raw`\b(?:PS|AWC|CASE|HO|SEC|PHC|BLK|DIST|SPL|GRV|AWW|ASHA|REF|BEN|W)-[A-Za-z0-9-]+|\bSB[1-4]\b`;
const ID_TOKEN = new RegExp(ID_SOURCE, "g");
const ONLY_ID_OR_NUMBER = new RegExp(String.raw`^(?:[\s\d.,:/%+–—-]*|(?:${ID_SOURCE})(?:[\s,·•/]+(?:${ID_SOURCE}))*)$`);
const URL_LIKE = /^(?:https?:\/\/|www\.)\S+$/i;

/** English text of each changed text node, so it can be put back. */
const original = new WeakMap<Node, string>();
const originalAttr = new WeakMap<Element, Map<string, string>>();
/** What this file last wrote, so its own changes are not taken for new English from React. */
const written = new WeakMap<Node, string>();
const writtenAttr = new WeakMap<Element, Map<string, string>>();

function column(language: string): 0 | 1 | null {
  if (language.startsWith("hi")) return 0;
  if (language.startsWith("mr")) return 1;
  return null;
}

/** The Hindi/Marathi for one piece of English, or null when nothing is known. */
export function translateText(text: string, language: string): string | null {
  const col = column(language);
  if (col === null) return null;
  const trimmed = text.trim();
  if (!trimmed || !/[A-Za-z]/.test(trimmed)) return null;
  if (ONLY_ID_OR_NUMBER.test(trimmed) || URL_LIKE.test(trimmed)) return null;
  const lead = text.slice(0, text.indexOf(trimmed));
  const tail = text.slice(lead.length + trimmed.length);
  const row = STITCH_WORDS[trimmed];
  if (row) return lead + row[col] + tail;
  for (const [pattern, words] of WORD_PATTERNS) {
    const match = pattern.exec(trimmed);
    if (match) {
      // Kept pieces can be words too (an item name, a hospital): translate them when known.
      const piece = (n: string) => {
        const value = match[Number(n)] ?? "";
        return value.length < trimmed.length ? (translateText(value, language) ?? value) : value;
      };
      return lead + words[col].replace(/\$(\d)/g, (_, n: string) => piece(n)) + tail;
    }
  }
  // Pieces joined with " · " or " • ": translate each piece on its own.
  const joiner = trimmed.includes(" · ") ? " · " : trimmed.includes(" • ") ? " • " : null;
  if (joiner) {
    const parts = trimmed.split(joiner).map((part) => translateText(part, language) ?? part);
    const joined = parts.join(joiner);
    if (joined !== trimmed) return lead + joined + tail;
  }
  // React splits "Label ({count})" and "{code} · dose {n}" into pieces: handle the word pieces.
  const open = /^(.*\S) \($/.exec(trimmed);
  if (open) {
    const label = translateText(open[1], language);
    if (label) return lead + label + " (" + tail;
  }
  const after = /^([·•]) (.+)$/.exec(trimmed);
  if (after) {
    const rest = translateText(after[2], language);
    if (rest) return lead + after[1] + " " + rest + tail;
  }
  // "Label: value" and "Label (3)": translate the label, keep the value.
  const labelled = /^([^:()]+?)(: .*|:|\s\(\d+\))$/.exec(trimmed);
  if (labelled) {
    const label = STITCH_WORDS[labelled[1]] ?? STITCH_WORDS[`${labelled[1]}:`];
    if (label) return lead + label[col].replace(/:$/, "") + labelled[2] + tail;
  }
  // Names and places: swap the known words, keep everything else as it is.
  let changed = false;
  // Hide IDs first so a word inside "PS-SB1-CHSAMC" is never swapped.
  const ids: string[] = [];
  const masked = trimmed.replace(ID_TOKEN, (id) => `\uE000${ids.push(id) - 1}\uE001`);
  const swapped = masked.replace(LATIN_WORD, (word) => {
    const bare = word.replace(/\.$/, "");
    const hit = DEVANAGARI[word] ?? DEVANAGARI[bare];
    if (!hit) return word;
    changed = true;
    return hit + (DEVANAGARI[word] ? "" : word.slice(bare.length));
  });
  const named = swapped.replace(/\uE000(\d+)\uE001/g, (_, n: string) => ids[Number(n)]);
  return changed ? lead + named + tail : null;
}

/**
 * What to show for a piece of English in a language. Always worked out from the original English,
 * so EN -> हिं -> मर -> EN gives back exactly the same English.
 */
export function shownText(english: string, language: string): string {
  return translateText(english, language) ?? english;
}

function fixText(node: Text, language: string) {
  const parent = node.parentElement;
  if (!parent || SKIP.has(parent.tagName) || parent.closest(".material-symbols-outlined, [data-no-translate]")) return;
  // An option with no value attribute takes its value from its text: pin the English value first
  // so changing the shown words never changes what the form sends.
  if (parent.tagName === "OPTION" && !parent.hasAttribute("value") && column(language) !== null) {
    parent.setAttribute("value", (parent as HTMLOptionElement).value);
  }
  // Unless the node still shows this file's last change, its current text is the source.
  if (!written.has(node) || node.nodeValue !== written.get(node)) {
    original.delete(node);
    written.delete(node);
  }
  if (column(language) === null) {
    const savedEnglish = original.get(node);
    const lastWritten = written.get(node);
    if (savedEnglish !== undefined && node.nodeValue === lastWritten && node.nodeValue !== savedEnglish) {
      node.nodeValue = savedEnglish;
    }
    original.delete(node);
    written.delete(node);
    return;
  }
  const english = original.get(node) ?? node.nodeValue ?? "";
  const shown = shownText(english, language);
  if (node.nodeValue !== shown) {
    original.set(node, english);
    written.set(node, shown);
    node.nodeValue = shown;
  }
}

function fixAttributes(element: Element, language: string) {
  if (element.closest("[data-no-translate]")) return;
  for (const name of ATTRIBUTES) {
    const value = element.getAttribute(name);
    if (value === null) continue;
    if (!writtenAttr.get(element)?.has(name) || value !== writtenAttr.get(element)?.get(name)) {
      originalAttr.get(element)?.delete(name);
      writtenAttr.get(element)?.delete(name);
    }
    const saved = originalAttr.get(element);
    const savedWritten = writtenAttr.get(element);
    if (column(language) === null) {
      const english = saved?.get(name);
      const lastVal = savedWritten?.get(name);
      if (english !== undefined && value === lastVal && value !== english) {
        element.setAttribute(name, english);
      }
      saved?.delete(name);
      savedWritten?.delete(name);
      continue;
    }
    const english = saved?.get(name) ?? value;
    const shown = shownText(english, language);
    if (value !== shown) {
      let nextSaved = saved;
      if (!nextSaved) originalAttr.set(element, (nextSaved = new Map()));
      nextSaved.set(name, english);
      let nextWritten = savedWritten;
      if (!nextWritten) writtenAttr.set(element, (nextWritten = new Map()));
      nextWritten.set(name, shown);
      element.setAttribute(name, shown);
    }
  }
}

function walk(root: Node, language: string) {
  if (root.nodeType === Node.TEXT_NODE) return fixText(root as Text, language);
  if (!(root instanceof Element) || SKIP.has(root.tagName)) return;
  fixAttributes(root, language);
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (node.nodeType === Node.TEXT_NODE) fixText(node as Text, language);
    else fixAttributes(node as Element, language);
  }
}

export function startAutoTranslate(root: HTMLElement) {
  const run = (nodes: Iterable<Node>, language = i18n.language) => {
    for (const node of nodes) walk(node, language);
  };
  // Changes are gathered and handled together once per tick, before the screen is drawn.
  const pending = new Set<Node>();
  let queued = false;
  const flush = () => {
    queued = false;
    const nodes = [...pending];
    pending.clear();
    run(nodes);
  };
  const schedule = (nodes: Iterable<Node>) => {
    for (const node of nodes) pending.add(node);
    if (!queued) {
      queued = true;
      queueMicrotask(flush);
    }
  };
  const observer = new MutationObserver((records) => {
    const nodes = new Set<Node>();
    for (const record of records) {
      if (record.type === "characterData") {
        const nextVal = record.target.nodeValue ?? "";
        if (nextVal === written.get(record.target)) continue;
        if (column(i18n.language) !== null && /[\u0900-\u097F]/.test(nextVal) && !/[A-Za-z]/.test(nextVal)) {
          // React rendered a localized string directly; release any prior English mapping.
          original.delete(record.target);
          written.delete(record.target);
          continue;
        }
        // React wrote new English into a node: remember it as the new English.
        original.set(record.target, nextVal);
        nodes.add(record.target);
      } else if (record.type === "attributes") {
        const element = record.target as Element;
        const name = record.attributeName ?? "";
        const value = element.getAttribute(name);
        const savedWritten = writtenAttr.get(element);
        if (savedWritten?.has(name) && value !== null && value === savedWritten.get(name)) continue;
        originalAttr.get(element)?.delete(name);
        savedWritten?.delete(name);
        nodes.add(element);
      } else {
        record.addedNodes.forEach((node) => nodes.add(node));
      }
    }
    schedule(nodes);
  });
  observer.observe(root, {
    subtree: true,
    childList: true,
    characterData: true,
    attributes: true,
    attributeFilter: [...ATTRIBUTES],
  });
  run([root]);
  i18n.on("languageChanged", (lng) => run([root], lng));
  // A new page: look at the whole screen again once it has drawn.
  const onRoute = () => requestAnimationFrame(() => schedule([root]));
  for (const method of ["pushState", "replaceState"] as const) {
    const native = history[method].bind(history);
    history[method] = ((...args: Parameters<History["pushState"]>) => {
      native(...args);
      onRoute();
    }) as History["pushState"];
  }
  window.addEventListener("popstate", onRoute);
}
