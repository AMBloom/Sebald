/**
 * Deterministic length-indexed bridge grammar engine for Sebald 2.0 (0x21).
 *
 * Exact TypeScript port of ``src/sebald_core/grammar.py``:
 * - Linear-time (O(N), zero backtracking) grammatically composed prose around
 *   keyed codeword slots drawn from ``lexicon_v2_nouns.txt``.
 * - Opening contexts have exact length 5, embed at least one ``[DECOY]`` noun,
 *   and end in a vowel-agnostic determiner.
 * - Bridges for hop ``h in [3, 9]`` have exact length ``L = h - 1 in [2, 8]``
 *   and end in a vowel-agnostic determiner.
 * - Every bridge with ``L >= 5`` embeds at least one ``[DECOY]`` noun and keeps
 *   every contiguous literal run at ``<= 4`` tokens.
 * - Within-dispatch ``seen5Grams`` filtering prevents repeated non-function
 *   5-grams even at the Maximum (256B / 222-slot) tier.
 * - Compact ``START`` / ``MID`` / ``CLOSE`` clause state machine embeds
 *   sentence boundaries and variable commas (0..3 per sentence) without
 *   altering token indices.
 */

import { type FillerRng, defaultCsprngRng } from "./filler";

export const DECOY_SLOT = "[DECOY]";

export const DETERMINERS_VOWEL_AGNOSTIC: ReadonlySet<string> = new Set([
  "the",
  "this",
  "that",
  "each",
  "every",
  "one",
  "our",
  "their",
  "no",
]);

const _INDEFINITE_ARTICLES: ReadonlySet<string> = new Set(["a", "an"]);

const _ALL_DETERMINERS: ReadonlySet<string> = new Set([
  ...DETERMINERS_VOWEL_AGNOSTIC,
  ..._INDEFINITE_ARTICLES,
  "these",
  "those",
  "your",
  "my",
  "his",
  "her",
  "its",
  "some",
  "any",
  "all",
  "both",
  "several",
  "two",
  "three",
  "four",
  "five",
  "six",
  "seven",
  "eight",
  "nine",
  "ten",
  "twelve",
]);

const _PREPOSITIONS: ReadonlySet<string> = new Set([
  "in", "on", "at", "by", "for", "from", "with", "within", "into", "onto",
  "upon", "under", "over", "above", "below", "beneath", "beside", "behind",
  "beyond", "near", "against", "across", "along", "among", "around",
  "through", "throughout", "toward", "towards", "before", "after", "during",
  "until", "without", "except", "of", "between", "inside", "outside",
  "concerning", "regarding", "prior", "amid", "past",
]);

const _FUNCTION_WORDS: ReadonlySet<string> = new Set([
  ..._ALL_DETERMINERS,
  ..._PREPOSITIONS,
  "and", "or", "but", "yet", "nor", "while", "whereas", "when", "whenever",
  "although", "though", "unless", "lest", "since", "because", "whether",
  "if", "so", "once", "than", "then",
  "is", "are", "was", "were", "be", "been", "being", "has", "have", "had",
  "do", "does", "did", "will", "would", "should", "could", "must", "may",
  "might", "can", "shall",
  "it", "them", "they", "we", "he", "she", "there", "who", "which", "whom",
  "whose", "him", "us", "me", "you", "itself", "themselves", "ourselves",
  "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
]);

const _LOCATIVE_INVERSION_VERBS: ReadonlySet<string> = new Set([
  "stood",
  "sat",
  "lay",
  "rested",
  "hung",
  "waited",
  "lingered",
  "gleamed",
  "appeared",
  "settled",
  "remained",
  "leaned",
]);

const _TRUE_PREPOSITIONS: ReadonlySet<string> = new Set(
  Array.from(_PREPOSITIONS).filter(
    (p) => p !== "before" && p !== "after" && p !== "until",
  ),
);

const _LOCATIVE_ALLOWED_FOLLOWERS: ReadonlySet<string> = new Set([
  "and",
  "with",
  "near",
  "beside",
  "beneath",
  "above",
  "below",
  "under",
  "inside",
  "behind",
  "beyond",
  "along",
  "around",
  "against",
]);

const _TAIL_BARE_FINITE_VERBS: ReadonlySet<string> = new Set([
  "remained", "rested", "waited", "stood", "settled", "awaited", "stayed",
  "departed", "held", "lingered", "earned", "concluded", "dispersed",
  "cooled", "returned", "cleared", "logged", "required", "passed", "showed",
  "appeared", "sat", "lay", "hung", "leaned", "warmed", "packed", "drifted",
  "offered", "matched", "bore", "kept", "framed", "crossed", "faced",
]);

const _LOWER_ALPHA_RE = /^[a-z]+$/;
const _REQUIRED_BRIDGE_LENGTHS: readonly number[] = [2, 3, 4, 5, 6, 7, 8];

/** Exact-length scaffold ending in a vowel-agnostic determiner. */
export interface BridgeTemplate {
  readonly tokens: readonly string[];
  readonly startsSentence: boolean;
  readonly commaAfter: readonly number[];
  readonly commaAfterPrev: boolean;
}

/** Grammatical closing phrase (4..8 tokens) terminating the final sentence. */
export interface ClosingTail {
  readonly tokens: readonly string[];
  readonly startsSentence: boolean;
  readonly commaAfter: readonly number[];
  readonly commaAfterPrev: boolean;
}

/** Validated per-carrier length-indexed grammar for protocol 0x21. */
export interface CarrierGrammarSpec {
  readonly carrierId: number;
  readonly slug: string;
  readonly openings: readonly BridgeTemplate[];
  readonly bridges: Readonly<Record<number, readonly BridgeTemplate[]>>;
  readonly closingTails: readonly ClosingTail[];
}

/** Helper to construct a frozen BridgeTemplate with defaults. */
export function bt(
  tokens: readonly string[],
  opts?: {
    startsSentence?: boolean;
    commaAfter?: readonly number[];
    commaAfterPrev?: boolean;
  },
): BridgeTemplate {
  return Object.freeze({
    tokens: Object.freeze([...tokens]),
    startsSentence: opts?.startsSentence ?? false,
    commaAfter: Object.freeze([...(opts?.commaAfter ?? [])]),
    commaAfterPrev: opts?.commaAfterPrev ?? false,
  });
}

/** Helper to construct a frozen ClosingTail with defaults. */
export function ct(
  tokens: readonly string[],
  opts?: {
    startsSentence?: boolean;
    commaAfter?: readonly number[];
    commaAfterPrev?: boolean;
  },
): ClosingTail {
  return Object.freeze({
    tokens: Object.freeze([...tokens]),
    startsSentence: opts?.startsSentence ?? false,
    commaAfter: Object.freeze([...(opts?.commaAfter ?? [])]),
    commaAfterPrev: opts?.commaAfterPrev ?? false,
  });
}

function _validateTokensCommon(
  tokens: readonly string[],
  label: string,
  endsWithDet: boolean,
  commaAfter: readonly number[],
): void {
  if (tokens.length === 0) {
    throw new Error(`${label}: template must not be empty.`);
  }
  for (let idx = 0; idx < tokens.length; idx++) {
    const tok = tokens[idx]!;
    if (tok === DECOY_SLOT) {
      if (idx > 0 && _INDEFINITE_ARTICLES.has(tokens[idx - 1]!)) {
        throw new Error(
          `${label}: bare '${tokens[idx - 1]}' must not immediately precede ${DECOY_SLOT}.`,
        );
      }
    } else if (!_LOWER_ALPHA_RE.test(tok)) {
      throw new Error(`${label}: non-lowercase-ASCII token '${tok}'.`);
    }
    if (idx > 0) {
      const prev = tokens[idx - 1]!;
      if (prev !== DECOY_SLOT && tok !== DECOY_SLOT) {
        if (_ALL_DETERMINERS.has(prev) && _ALL_DETERMINERS.has(tok)) {
          throw new Error(
            `${label}: consecutive determiners '${prev}' '${tok}'.`,
          );
        }
        if (_PREPOSITIONS.has(prev) && _PREPOSITIONS.has(tok)) {
          throw new Error(
            `${label}: consecutive prepositions '${prev}' '${tok}'.`,
          );
        }
      }
    }
  }

  if (endsWithDet) {
    const last = tokens[tokens.length - 1]!;
    if (_INDEFINITE_ARTICLES.has(last)) {
      throw new Error(
        `${label}: bare '${last}' must not immediately precede a [CODEWORD] slot.`,
      );
    }
    if (!DETERMINERS_VOWEL_AGNOSTIC.has(last)) {
      throw new Error(
        `${label}: must end with a vowel-agnostic determiner; got '${last}'.`,
      );
    }
  }

  // Reject subjectless PREP DET [DECOY] <non-locative verb> patterns unless
  // an explicit subject clause follows a comma at index 2.
  if (
    tokens.length >= 4 &&
    _TRUE_PREPOSITIONS.has(tokens[0]!) &&
    _ALL_DETERMINERS.has(tokens[1]!) &&
    tokens[2] === DECOY_SLOT &&
    !commaAfter.includes(2) &&
    !_LOCATIVE_INVERSION_VERBS.has(tokens[3]!) &&
    !_LOCATIVE_ALLOWED_FOLLOWERS.has(tokens[3]!)
  ) {
    throw new Error(
      `${label}: subjectless PREP DET ${DECOY_SLOT} verb '${tokens[3]}'; use a locative-inversion verb or explicit subject.`,
    );
  }

  for (const cIdx of commaAfter) {
    if (cIdx < 0 || cIdx >= tokens.length) {
      throw new Error(`${label}: commaAfter index ${cIdx} out of range.`);
    }
    if (endsWithDet && cIdx === tokens.length - 1) {
      throw new Error(
        `${label}: comma cannot be placed on trailing determiner.`,
      );
    }
    const cTok = tokens[cIdx]!;
    if (_ALL_DETERMINERS.has(cTok) || _PREPOSITIONS.has(cTok)) {
      throw new Error(
        `${label}: comma should not follow function word '${cTok}'.`,
      );
    }
  }
}

function _maxLiteralRun(tokens: readonly string[]): number {
  let best = 0;
  let cur = 0;
  for (const tok of tokens) {
    if (tok === DECOY_SLOT) {
      cur = 0;
    } else {
      cur += 1;
      if (cur > best) {
        best = cur;
      }
    }
  }
  return best;
}

/** Validate all syntactic, tokenizer, article, and 5-gram invariants on ``spec``. */
export function validateGrammarSpec(spec: CarrierGrammarSpec): void {
  if (spec.openings.length === 0) {
    throw new Error(`${spec.slug}: openings must not be empty.`);
  }
  for (let i = 0; i < spec.openings.length; i++) {
    const tpl = spec.openings[i]!;
    const label = `${spec.slug}:opening[${i}]`;
    if (tpl.tokens.length !== 5) {
      throw new Error(
        `${label}: opening must have exact length 5, got ${tpl.tokens.length}.`,
      );
    }
    if (!tpl.tokens.includes(DECOY_SLOT)) {
      throw new Error(
        `${label}: opening must contain at least one ${DECOY_SLOT}.`,
      );
    }
    if (tpl.startsSentence || tpl.commaAfterPrev) {
      throw new Error(
        `${label}: opening cannot set startsSentence or commaAfterPrev.`,
      );
    }
    _validateTokensCommon(tpl.tokens, label, true, tpl.commaAfter);
  }

  for (const length of _REQUIRED_BRIDGE_LENGTHS) {
    const group = spec.bridges[length] ?? [];
    if (group.length === 0) {
      throw new Error(
        `${spec.slug}: missing bridge templates for length ${length}.`,
      );
    }
    for (let i = 0; i < group.length; i++) {
      const tpl = group[i]!;
      const label = `${spec.slug}:bridge[${length}][${i}]`;
      if (tpl.tokens.length !== length) {
        throw new Error(
          `${label}: expected length ${length}, got ${tpl.tokens.length}.`,
        );
      }
      if (tpl.startsSentence && tpl.commaAfterPrev) {
        throw new Error(
          `${label}: cannot both start a sentence and follow a comma.`,
        );
      }
      if (length >= 5) {
        if (!tpl.tokens.includes(DECOY_SLOT)) {
          throw new Error(
            `${label}: length-${length} bridge must contain at least one ${DECOY_SLOT}.`,
          );
        }
        if (_maxLiteralRun(tpl.tokens) >= 5) {
          throw new Error(
            `${label}: length-${length} bridge has contiguous literal run >= 5.`,
          );
        }
      }
      _validateTokensCommon(tpl.tokens, label, true, tpl.commaAfter);
    }
  }

  if (spec.closingTails.length === 0) {
    throw new Error(`${spec.slug}: closingTails must not be empty.`);
  }
  for (let i = 0; i < spec.closingTails.length; i++) {
    const tail = spec.closingTails[i]!;
    const label = `${spec.slug}:tail[${i}]`;
    if (tail.tokens.length < 4 || tail.tokens.length > 8) {
      throw new Error(
        `${label}: tail length must be in [4, 8], got ${tail.tokens.length}.`,
      );
    }
    if (tail.startsSentence && tail.commaAfterPrev) {
      throw new Error(
        `${label}: tail cannot both start a sentence and follow a comma.`,
      );
    }
    const last = tail.tokens[tail.tokens.length - 1]!;
    if (_ALL_DETERMINERS.has(last) || _PREPOSITIONS.has(last)) {
      throw new Error(
        `${label}: tail must not end with dangling function word '${last}'.`,
      );
    }
    if (!tail.startsSentence && _TAIL_BARE_FINITE_VERBS.has(tail.tokens[0]!)) {
      throw new Error(
        `${label}: non-sentence-starting tail must not begin with bare finite verb '${tail.tokens[0]}'.`,
      );
    }
    _validateTokensCommon(tail.tokens, label, false, tail.commaAfter);
  }
}

/** Expose function-word check for adversarial grammar auditing in tests. */
export function isFunctionWord(word: string): boolean {
  return _FUNCTION_WORDS.has(word);
}

/** Expose determiner check for adversarial grammar auditing in tests. */
export function isDeterminer(word: string): boolean {
  return _ALL_DETERMINERS.has(word);
}

/** Expose preposition check for adversarial grammar auditing in tests. */
export function isPreposition(word: string): boolean {
  return _PREPOSITIONS.has(word);
}

function _newNonFunction5Grams(
  prevTail: readonly string[],
  emitted: readonly string[],
): string[] {
  const combined = [...prevTail, ...emitted];
  if (combined.length < 5) {
    return [];
  }
  const start = Math.max(0, prevTail.length - 4);
  const grams: string[] = [];
  for (let i = start; i < combined.length - 4; i++) {
    let allFunc = true;
    for (let k = 0; k < 5; k++) {
      if (!_FUNCTION_WORDS.has(combined[i + k]!)) {
        allFunc = false;
        break;
      }
    }
    if (allFunc) {
      continue;
    }
    grams.push(combined.slice(i, i + 5).join(" "));
  }
  return grams;
}

function _hasInternalDuplicates(grams: readonly string[]): boolean {
  const s = new Set<string>();
  for (const g of grams) {
    if (s.has(g)) {
      return true;
    }
    s.add(g);
  }
  return false;
}

function _instantiateTokens(
  tokens: readonly string[],
  nouns: readonly string[],
  gen: FillerRng,
): string[] {
  return tokens.map((tok) => (tok === DECOY_SLOT ? gen.choice(nouns) : tok));
}

function _pickBridgeCandidates(
  templates: readonly BridgeTemplate[],
  wordsInSent: number,
  commasInSent: number,
  gen: FillerRng,
): BridgeTemplate[] {
  const commaOk = templates.filter(
    (t) =>
      commasInSent + t.commaAfter.length + (t.commaAfterPrev ? 1 : 0) <= 3,
  );
  let pool: readonly BridgeTemplate[];
  if (commaOk.length > 0) {
    pool = commaOk;
  } else {
    const noComma = templates.filter(
      (t) => t.commaAfter.length === 0 && !t.commaAfterPrev,
    );
    pool = noComma.length > 0 ? noComma : templates;
  }

  const mid = pool.filter((t) => !t.startsSentence);
  const close = pool.filter((t) => t.startsSentence);

  let primary: BridgeTemplate[];
  let secondary: BridgeTemplate[];
  if (wordsInSent <= 8) {
    // START state: prefer mid-sentence continuations.
    primary = mid;
    secondary = close;
  } else if (wordsInSent >= 23) {
    // CLOSE state: prefer sentence-closing bridges.
    primary = close;
    secondary = mid;
  } else {
    // MID state: blend naturally (bias slightly toward closing after 16 words).
    const wantClose =
      close.length > 0 && gen.random() < (wordsInSent >= 16 ? 0.45 : 0.25);
    primary = wantClose ? close : mid;
    secondary = wantClose ? mid : close;
  }

  const ordered: BridgeTemplate[] = [];
  if (primary.length > 0) {
    const pCopy = [...primary];
    gen.shuffle(pCopy);
    ordered.push(...pCopy);
  }
  if (secondary.length > 0) {
    const sCopy = [...secondary];
    gen.shuffle(sCopy);
    ordered.push(...sCopy);
  }
  return ordered;
}

function _capitalize(word: string): string {
  return word.length === 0
    ? word
    : word.slice(0, 1).toUpperCase() + word.slice(1).toLowerCase();
}

function _formatSegment(
  words: readonly string[],
  capitalizeFirst: boolean,
  commaAfter: readonly number[],
): string[] {
  const commaSet = new Set(commaAfter);
  const out: string[] = new Array<string>(words.length);
  for (let idx = 0; idx < words.length; idx++) {
    let rendered =
      idx === 0 && capitalizeFirst ? _capitalize(words[idx]!) : words[idx]!;
    if (commaSet.has(idx)) {
      rendered += ",";
    }
    out[idx] = rendered;
  }
  return out;
}

/**
 * Render ``slotMap`` codewords into grammatically composed 0x21 prose.
 *
 * Every codeword token lands at its exact 0-based token index from ``slotMap``
 * with zero backtracking and O(N) runtime.
 */
export function renderGrammaticalProse(
  slotMap: ReadonlyMap<number, string>,
  spec: CarrierGrammarSpec,
  decoyNouns: readonly string[],
  rng: FillerRng = defaultCsprngRng,
): string {
  if (slotMap.size === 0) {
    throw new Error("slotMap must not be empty.");
  }
  if (decoyNouns.length === 0) {
    throw new Error("decoyNouns must not be empty.");
  }

  const sortedPositions = Array.from(slotMap.keys()).sort((a, b) => a - b);
  if (sortedPositions[0] !== 5) {
    throw new Error(
      `Expected first preamble slot at index 5; got ${sortedPositions[0]}.`,
    );
  }

  const seen5Grams = new Set<string>();
  const plainTokens: string[] = [];
  const sentences: string[] = [];
  let currentSent: string[] = [];
  let wordsInSent = 0;
  let commasInSent = 0;

  const recordGrams = (grams: readonly string[]): void => {
    for (const g of grams) {
      seen5Grams.add(g);
    }
  };

  // 1. Opening context (indices 0..4) + first codeword (index 5)
  const firstCw = slotMap.get(5)!;
  const openingList = [...spec.openings];
  rng.shuffle(openingList);
  let chosenOpening = openingList[0]!;
  let chosenOpeningWords = _instantiateTokens(
    chosenOpening.tokens,
    decoyNouns,
    rng,
  );
  let chosenGrams = _newNonFunction5Grams([], [...chosenOpeningWords, firstCw]);
  outerOpen: for (const tpl of openingList) {
    for (let attempt = 0; attempt < 4; attempt++) {
      const cand = _instantiateTokens(tpl.tokens, decoyNouns, rng);
      const grams = _newNonFunction5Grams([], [...cand, firstCw]);
      if (!_hasInternalDuplicates(grams)) {
        chosenOpening = tpl;
        chosenOpeningWords = cand;
        chosenGrams = grams;
        break outerOpen;
      }
    }
  }

  recordGrams(chosenGrams);
  plainTokens.push(...chosenOpeningWords, firstCw);
  currentSent.push(
    ..._formatSegment(chosenOpeningWords, true, chosenOpening.commaAfter),
    firstCw,
  );
  wordsInSent = 6;
  commasInSent = chosenOpening.commaAfter.length;

  // 2. Exact-length bridges + codewords for all remaining slots
  for (let idx = 1; idx < sortedPositions.length; idx++) {
    const prevPos = sortedPositions[idx - 1]!;
    const pos = sortedPositions[idx]!;
    const bridgeLen = pos - prevPos - 1;
    const templates = spec.bridges[bridgeLen];
    if (templates === undefined || templates.length === 0) {
      throw new Error(
        `${spec.slug}: no bridge templates for length ${bridgeLen} (hop ${pos - prevPos}).`,
      );
    }
    const nextCw = slotMap.get(pos)!;
    const prevTail = plainTokens.slice(-4);

    const candidates = _pickBridgeCandidates(
      templates,
      wordsInSent,
      commasInSent,
      rng,
    );

    let chosenTpl: BridgeTemplate | null = null;
    let chosenWords: string[] | null = null;
    let chosenNewGrams: string[] = [];

    // Fast bounded search for a collision-free (template, decoy_draws) pair.
    const attemptsBudget = 32;
    let attempts = 0;
    for (const tpl of candidates) {
      const draws = tpl.tokens.includes(DECOY_SLOT) ? 4 : 1;
      for (let d = 0; d < draws; d++) {
        attempts += 1;
        const cand = _instantiateTokens(tpl.tokens, decoyNouns, rng);
        const newGrams = _newNonFunction5Grams(prevTail, [...cand, nextCw]);
        if (
          !_hasInternalDuplicates(newGrams) &&
          newGrams.every((g) => !seen5Grams.has(g))
        ) {
          chosenTpl = tpl;
          chosenWords = cand;
          chosenNewGrams = newGrams;
          break;
        }
        if (attempts >= attemptsBudget) {
          break;
        }
      }
      if (chosenTpl !== null || attempts >= attemptsBudget) {
        break;
      }
    }

    // Fallback: scan remaining unused templates once if budget hit.
    if (chosenTpl === null) {
      for (const tpl of candidates) {
        const cand = _instantiateTokens(tpl.tokens, decoyNouns, rng);
        const newGrams = _newNonFunction5Grams(prevTail, [...cand, nextCw]);
        if (
          !_hasInternalDuplicates(newGrams) &&
          newGrams.every((g) => !seen5Grams.has(g))
        ) {
          chosenTpl = tpl;
          chosenWords = cand;
          chosenNewGrams = newGrams;
          break;
        }
      }
    }

    if (chosenTpl === null || chosenWords === null) {
      chosenTpl = candidates[0]!;
      chosenWords = _instantiateTokens(chosenTpl.tokens, decoyNouns, rng);
      chosenNewGrams = _newNonFunction5Grams(prevTail, [
        ...chosenWords,
        nextCw,
      ]);
    }

    recordGrams(chosenNewGrams);
    plainTokens.push(...chosenWords, nextCw);

    if (chosenTpl.startsSentence) {
      sentences.push(currentSent.join(" ") + ".");
      currentSent = [
        ..._formatSegment(chosenWords, true, chosenTpl.commaAfter),
        nextCw,
      ];
      wordsInSent = chosenWords.length + 1;
      commasInSent = chosenTpl.commaAfter.length;
    } else {
      if (chosenTpl.commaAfterPrev && commasInSent < 3) {
        currentSent[currentSent.length - 1] =
          currentSent[currentSent.length - 1]! + ",";
        commasInSent += 1;
      }
      currentSent.push(
        ..._formatSegment(chosenWords, false, chosenTpl.commaAfter),
        nextCw,
      );
      wordsInSent += chosenWords.length + 1;
      commasInSent += chosenTpl.commaAfter.length;
    }
  }

  // 3. Closing tail (4..8 tokens)
  const prevTail = plainTokens.slice(-4);
  const filteredTails = spec.closingTails.filter(
    (t) =>
      t.startsSentence ||
      commasInSent + t.commaAfter.length + (t.commaAfterPrev ? 1 : 0) <= 3,
  );
  const tailCandidates =
    filteredTails.length > 0 ? filteredTails : [...spec.closingTails];
  rng.shuffle(tailCandidates);
  if (wordsInSent >= 20) {
    tailCandidates.sort(
      (a, b) => (a.startsSentence ? 0 : 1) - (b.startsSentence ? 0 : 1),
    );
  }

  let chosenClosing = tailCandidates[0]!;
  let chosenClosingWords = _instantiateTokens(
    chosenClosing.tokens,
    decoyNouns,
    rng,
  );
  let chosenClosingGrams = _newNonFunction5Grams(prevTail, chosenClosingWords);
  outerTail: for (const tpl of tailCandidates) {
    const draws = tpl.tokens.includes(DECOY_SLOT) ? 4 : 1;
    for (let d = 0; d < draws; d++) {
      const cand = _instantiateTokens(tpl.tokens, decoyNouns, rng);
      const newGrams = _newNonFunction5Grams(prevTail, cand);
      if (
        !_hasInternalDuplicates(newGrams) &&
        newGrams.every((g) => !seen5Grams.has(g))
      ) {
        chosenClosing = tpl;
        chosenClosingWords = cand;
        chosenClosingGrams = newGrams;
        break outerTail;
      }
    }
  }

  recordGrams(chosenClosingGrams);
  if (chosenClosing.startsSentence) {
    sentences.push(currentSent.join(" ") + ".");
    const closingSent = _formatSegment(
      chosenClosingWords,
      true,
      chosenClosing.commaAfter,
    );
    sentences.push(closingSent.join(" ") + ".");
  } else {
    if (chosenClosing.commaAfterPrev && commasInSent < 3) {
      currentSent[currentSent.length - 1] =
        currentSent[currentSent.length - 1]! + ",";
    }
    currentSent.push(
      ..._formatSegment(chosenClosingWords, false, chosenClosing.commaAfter),
    );
    sentences.push(currentSent.join(" ") + ".");
  }

  // 4. Paragraph grouping (3..5 sentences per paragraph)
  const paragraphs: string[] = [];
  let pIdx = 0;
  while (pIdx < sentences.length) {
    const pLen = rng.randint(3, 5);
    paragraphs.push(sentences.slice(pIdx, pIdx + pLen).join(" "));
    pIdx += pLen;
  }

  return paragraphs.join("\n\n");
}
