/**
 * "Ask CartCrush": turn a sentence like "warm jacket under ₹1,000 for my dad" into the deal
 * filters the catalogue already understands (keywords, max price, who it's for). No AI service:
 * it runs in the browser, instantly and free.
 */
/** Fired on window when a new search replaces the query on /deals (see AskBar, Catalog). */
export const ASK_EVENT = "cartcrush:ask";

export type Ask = { words: string[]; max?: number; min?: number; who?: "men" | "women" | "kids" };

const WHO: [Ask["who"], RegExp][] = [
  ["women", /\b(women|woman|womens|ladies|her|she|mom|mother|mum|wife|girlfriend|sister|daughter in law|bhabhi|didi|aunt)\b/i],
  ["men", /\b(men|man|mens|him|he|dad|father|papa|husband|boyfriend|brother|bhai|uncle)\b/i],
  ["kids", /\b(kids?|child|children|son|daughter|baby|toddler|boy|girl)\b/i],
];
const STOP = new Set(
  "a an the for my me to of and or with in on at under below less than within upto up over above from best good nice cheap cheapest new buy deal deals gift gifts present something some any i need want looking find show please".split(
    " ",
  ),
);
/**
 * Words that mean the same product, so "earbuds" also finds "earphones". Each group is
 * two-way: any word in it matches every other word in it.
 */
const GROUPS: string[][] = [
  ["earbud", "earphone", "headphone", "headset", "neckband", "tws", "airpod"],
  ["speaker", "soundbar", "sound bar"],
  ["phone", "mobile", "smartphone"],
  ["smartwatch", "smart watch", "fitness band", "fitness tracker"],
  ["watch", "wristwatch"],
  ["tshirt", "t-shirt", "t shirt", "tee"],
  ["shoe", "sneaker", "footwear", "loafer", "sandal", "slipper", "flip flop", "boot"],
  ["bag", "handbag", "backpack", "sling", "tote", "purse", "wallet", "luggage", "trolley"],
  ["jacket", "puffer", "coat", "windcheater", "blazer"],
  ["sweater", "pullover", "cardigan", "sweatshirt", "hoodie", "fleece"],
  ["kurta", "kurti"],
  ["saree", "sari"],
  ["jeans", "denim"],
  ["trouser", "pant", "jogger", "track pant", "chino"],
  ["tv", "television"],
  ["laptop", "notebook", "macbook", "chromebook"],
  ["diaper", "nappy", "nappies", "pant style"],
  ["trimmer", "shaver", "razor", "groomer"],
  ["perfume", "fragrance", "deo", "deodorant", "body mist", "attar"],
  ["mixer", "grinder", "blender", "juicer"],
  ["bottle", "flask", "tumbler", "sipper"],
  ["necklace", "pendant", "chain", "mangalsutra"],
  ["earring", "jhumka", "studs"],
  ["bedsheet", "bed sheet", "bedspread"],
  ["blanket", "quilt", "comforter", "dohar", "razai"],
  ["heater", "blower", "radiator"],
  ["geyser", "water heater", "immersion"],
  ["toy", "game", "puzzle", "lego", "blocks"],
  ["charger", "adapter", "power bank", "cable"],
];
const WORD_GROUP = new Map<string, string[]>();
for (const g of GROUPS) for (const w of g) WORD_GROUP.set(w, g);

/** Everyday words that stand for a whole set of products. */
const IDEAS: Record<string, string[]> = {
  warm: ["jacket", "sweater", "sweatshirt", "hoodie", "thermal", "blanket", "heater", "shawl", "fleece", "cardigan"],
  winter: ["jacket", "sweater", "sweatshirt", "hoodie", "thermal", "blanket", "heater", "shawl", "fleece", "cardigan"],
  audio: ["earbud", "earphone", "headphone", "neckband", "speaker", "soundbar"],
  music: ["earbud", "earphone", "headphone", "neckband", "speaker", "soundbar"],
  footwear: ["shoe", "sneaker", "sandal", "slipper", "loafer", "boot", "heel", "flat"],
  jewellery: ["necklace", "earring", "bracelet", "ring", "pendant", "anklet", "bangle", "jhumka", "chain"],
  jewelry: ["necklace", "earring", "bracelet", "ring", "pendant", "anklet", "bangle", "jhumka", "chain"],
  kitchen: ["kitchen", "cookware", "frying pan", "kadai", "mixer", "kettle", "bottle", "container", "tawa", "pressure cooker"],
  baby: ["baby", "diaper", "infant", "toddler", "newborn"],
};

/** Strip a plural ending: earbuds -> earbud, watches -> watch, accessories -> accessory. */
function stem(w: string): string {
  if (w.length > 4 && w.endsWith("ies")) return `${w.slice(0, -3)}y`;
  if (w.length > 4 && /(ch|sh|x|ss)es$/.test(w)) return w.slice(0, -2);
  if (w.length > 3 && w.endsWith("s") && !w.endsWith("ss")) return w.slice(0, -1);
  return w;
}

/** The phrases any of which counts as a match for one search word. */
export function alternatives(word: string): string[] {
  const w = word.toLowerCase();
  const s = stem(w);
  return [...new Set([...(IDEAS[w] ?? IDEAS[s] ?? []), ...(WORD_GROUP.get(w) ?? WORD_GROUP.get(s) ?? []), s])];
}

/** True when a and b are at most one edit apart (one letter added, dropped or changed). */
function oneEdit(a: string, b: string): boolean {
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0;
  let j = 0;
  let edits = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) {
      i++;
      j++;
      continue;
    }
    if (++edits > 1) return false;
    if (a.length > b.length) i++;
    else if (b.length > a.length) j++;
    else {
      i++;
      j++;
    }
  }
  return edits + (a.length - i) + (b.length - j) <= 1;
}

const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
/** A phrase must start a word ("ring" fits "rings" but not "earring"; "tee" not "steel"). */
const starts = (text: string, phrase: string) => new RegExp(`(^|[^a-z0-9])${esc(phrase)}`).test(text);

function fits(text: string, tokens: string[], word: string): boolean {
  if (alternatives(word).some((a) => starts(text, a))) return true;
  // Small typos ("jaket", "earbds") for longer words only, so short words stay exact.
  const s = stem(word);
  return s.length >= 5 && tokens.some((tok) => tok.length >= 4 && oneEdit(s, stem(tok)));
}

function haystack(d: { title: string; brand?: string; category?: string }): { text: string; tokens: string[] } {
  const text = `${d.title} ${d.brand ?? ""} ${(d.category ?? "").replace(/-/g, " ")}`.toLowerCase();
  return { text, tokens: text.split(/[^a-z0-9]+/).filter(Boolean) };
}

/** True when the deal fits every search word (title, brand or category; related words and small typos count). */
export function dealMatches(d: { title: string; brand?: string; category?: string }, words: string[]): boolean {
  if (!words.length) return true;
  const h = haystack(d);
  return words.every((w) => fits(h.text, h.tokens, w));
}

/** How many of the search words the deal fits, for "closest matches" when nothing fits them all. */
export function matchScore(d: { title: string; brand?: string; category?: string }, words: string[]): number {
  const h = haystack(d);
  return words.filter((w) => fits(h.text, h.tokens, w)).length;
}

/** Title-only check, kept for older callers. */
export function titleMatches(title: string, words: string[]): boolean {
  return dealMatches({ title }, words);
}

function amount(s: string): number {
  const m = s.replace(/[,₹\s]/g, "").match(/^(\d+(?:\.\d+)?)(k)?$/i);
  return m ? Math.round(Number(m[1]) * (m[2] ? 1000 : 1)) : NaN;
}

export function parseAsk(text: string): Ask {
  let t = ` ${text.toLowerCase()} `;
  const out: Ask = { words: [] };
  const num = "₹?\\s?([\\d,]+(?:\\.\\d+)?k?)";
  const under = t.match(new RegExp(`\\b(?:under|below|less than|within|upto|up to|max|<)\\s*(?:rs\\.?|inr)?\\s*${num}`, "i"));
  if (under) {
    out.max = amount(under[1]);
    t = t.replace(under[0], " ");
  }
  const over = t.match(new RegExp(`\\b(?:over|above|more than|from|min|>)\\s*(?:rs\\.?|inr)?\\s*${num}`, "i"));
  if (over) {
    out.min = amount(over[1]);
    t = t.replace(over[0], " ");
  }
  for (const [who, rx] of WHO) {
    if (rx.test(t)) {
      out.who = who;
      t = t.replace(new RegExp(rx.source, "gi"), " ");
      break;
    }
  }
  out.words = t
    .replace(/[^a-z0-9\s-]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 1 && !STOP.has(w) && !/^\d+$/.test(w));
  return out;
}

/** /deals query string for an ask. */
export function askToQuery(text: string): string {
  const a = parseAsk(text);
  const p = new URLSearchParams();
  if (a.words.length) p.set("q", a.words.join(" "));
  if (a.max && Number.isFinite(a.max)) p.set("max", String(a.max));
  if (a.min && Number.isFinite(a.min)) p.set("min", String(a.min));
  if (a.who) p.set("for", a.who);
  p.set("ask", text.trim().slice(0, 120));
  return p.toString();
}
