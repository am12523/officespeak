/* ---------------- Deterministic metrics ----------------
   Readability and buzzword density are COMPUTED, not asked of the model, so
   the same text always scores the same. Mirrors backend/app/metrics.py.
   Professionalism stays a model judgment, since it has no formula.
   backend/tests/test_js_parity.py checks that both versions agree. */

export const BUZZWORDS = [
  "circle back", "touch base", "take this offline", "take it offline",
  "low hanging fruit", "low-hanging fruit", "move the needle", "loop in",
  "deep dive", "drill down", "boil the ocean", "run it up the flagpole",
  "put a pin in it", "reinvent the wheel", "think outside the box",
  "out of the box", "on the same page", "at the end of the day",
  "per my last email", "going forward", "moving forward", "next steps",
  "best practice", "best practices", "value add", "value-add",
  "core competency", "mission critical", "mission-critical",
  "thought leadership", "north star", "table stakes", "secret sauce",
  "game changer", "game-changer", "heavy lifting", "hard stop",
  "quick win", "in the weeds", "elephant in the room", "swim lane",
  "tiger team", "level set", "close of business", "end of day",
  "cross functional", "cross-functional", "open the kimono",
  "drink the kool-aid", "run point", "boots on the ground", "walk the talk", "sea change",
  "new normal", "no brainer", "no-brainer", "pain point", "pain points",
  "touch point", "touch points", "white space", "wiggle room",
  "organic growth", "paradigm shift", "win win", "win-win",
  "synergy", "synergies", "synergize", "leverage", "leveraging", "leveraged",
  "bandwidth", "alignment", "aligned", "actionable", "deliverable",
  "deliverables", "stakeholder", "stakeholders", "touchpoint", "touchpoints",
  "ecosystem", "granular", "holistic", "streamline", "streamlining",
  "optimize", "optimizing", "robust", "scalable", "ideate", "socialize",
  "cadence", "paradigm", "pivot", "disrupt", "disruptive", "unpack",
  "operationalize", "incentivize", "monetize", "productize", "iterate",
  "empower", "empowering", "proactive", "proactively", "seamless",
  "seamlessly", "utilize", "utilizing", "wheelhouse", "workstream",
  "workstreams", "roadmap", "pipeline", "visibility", "transparency",
  "learnings", "mindshare", "rightsize", "right-size", "sunset", "siloed",
  "silos", "cascade", "ping", "resonate", "impactful", "bleeding-edge",
  "kpi", "kpis", "roi", "eod", "cob", "asap", "synergistic",
];

const wordsOf = (text) => (String(text).toLowerCase().match(/[a-z0-9']+/g) || []);

function countSyllables(word) {
  const w = word.toLowerCase().replace(/^'+|'+$/g, "");
  if (!w) return 0;
  let n = (w.match(/[aeiouy]+/g) || []).length;
  if (w.endsWith("e") && !/(le|ee|ye)$/.test(w) && n > 1) n -= 1;
  return Math.max(1, n);
}

function countSentences(text) {
  const n = (String(text).trim().match(/[.!?]+(\s|$)/g) || []).length;
  return Math.max(1, n);
}

function fleschReadingEase(text) {
  const words = wordsOf(text);
  if (!words.length) return 0;
  const syllables = words.reduce((a, w) => a + countSyllables(w), 0);
  const score =
    206.835 - 1.015 * (words.length / countSentences(text)) - 84.6 * (syllables / words.length);
  return Math.round(Math.max(0, Math.min(100, score)) * 10) / 10;
}

function buzzwordDensity(text) {
  const words = wordsOf(text);
  if (!words.length) return 0;
  const flagged = new Array(words.length).fill(false);
  const phrases = [...BUZZWORDS].sort((a, b) => b.split(" ").length - a.split(" ").length);
  for (const phrase of phrases) {
    const tokens = wordsOf(phrase);
    if (!tokens.length || tokens.length > words.length) continue;
    for (let i = 0; i <= words.length - tokens.length; i++) {
      if (flagged.slice(i, i + tokens.length).some(Boolean)) continue;
      if (tokens.every((t, k) => words[i + k] === t)) {
        for (let j = i; j < i + tokens.length; j++) flagged[j] = true;
      }
    }
  }
  return Math.round((1000 * flagged.filter(Boolean).length) / words.length) / 10;
}

export const scoreText = (text) => ({
  readability: fleschReadingEase(text),
  buzzword_density: buzzwordDensity(text),
});
