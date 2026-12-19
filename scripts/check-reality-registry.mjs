#!/usr/bin/env node
// Validates docs/pipelinex/reality-registry.json against the invariants
// production actually runs (2026-12-19). No dependencies.
// Usage: node scripts/check-reality-registry.mjs [path-to-registry.json]
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const path = process.argv[2] ?? join(here, "..", "docs", "pipelinex", "reality-registry.json");
const reg = JSON.parse(readFileSync(path, "utf8"));
const fail = [];
const check = (cond, msg) => { if (!cond) fail.push(msg); };

check(reg.channels?.languages?.join() === "vi,en", "channels must be bilingual vi+en");
check(reg.channels?.pairPerArticle === true, "one VI+EN pair per article");
for (const p of ["facebook", "tiktok", "youtube"])
  check(reg.channels?.platforms?.includes(p), `missing platform ${p}`);
check(reg.voices?.vi?.main?.includes("Hải Đăng"), "VI main voice must be Hải Đăng");
check(reg.voices?.en?.main === "kokoro:am_michael", "EN main voice must be kokoro:am_michael");
check(!JSON.stringify(reg.voices).includes('"main": "vieneu:Mai Anh"'), "Mai Anh is retired");
check(reg.templateRules?.financeNeverKinetic === true, "finance must never use Kinetic");
check(reg.templateRules?.visualStandard?.minRealGraphicsSceneShare >= 0.6, "visual density >= 60%");
const sz = reg.safeZone ?? {};
check(sz.importantTextX?.[0] === 120 && sz.importantTextX?.[1] === 780, "important text x120-780");
check(sz.captionBottomY > 1248 && sz.captionBottomY <= sz.bottomY, "caption bottom must sit below the rejected y1248 box and inside bottomY");
check(sz.bottomY === 1440 && sz.topY === 250, "tight intersection top y250 / bottom y1440");
for (const g of ["humanizer-vi-en-before-voice", "three-way-article-asr-srt", "vision-qa-every-scene-plus-safe-overlay"])
  check(reg.gates?.includes(g), `missing gate ${g}`);
check(reg.assetSources?.openverseForbidden?.includes("nc"), "Openverse NC forbidden");

if (fail.length) { console.error("FAIL\n- " + fail.join("\n- ")); process.exit(1); }
console.log(`OK reality-registry ${reg.version}: ${reg.templates.length} templates, ${reg.gates.length} gates, safe zone x${sz.importantTextX.join("-")} captionBottom y${sz.captionBottomY}`);
