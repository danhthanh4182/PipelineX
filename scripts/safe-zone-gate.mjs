#!/usr/bin/env node
// Automatic safe-zone gate for PipelineX vertical production (Phase 1, 2026-12-19).
// Default profile is the house tight intersection `diemtin_tight`
// (important text x120-780, top y250, bottom y1440, caption bottom ~y1416 on
// 1080x1920), NOT the skill's looser `universal` profile.
// Usage:
//   node scripts/safe-zone-gate.mjs <boxes-or-job.json> [--platform NAME] [--preset NAME]
//   node scripts/safe-zone-gate.mjs --self-test
// Exit code mirrors the validator: 0 pass, 1 layout violation, 2 bad input.
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const validator = join(root, "skills", "video-safe-zone-studio", "scripts", "validate_safe_zone.py");
const templates = join(root, "skills", "video-safe-zone-studio", "templates");
const python = process.env.SAFEZONE_PYTHON || "python3";

function validate(file, platform, preset) {
  const args = [validator, platform, "--preset", preset, "--boxes", file];
  const r = spawnSync(python, args, { encoding: "utf8" });
  if (r.error) { console.error(`safe-zone gate: cannot start ${python}: ${r.error.message}`); return 2; }
  if (r.stdout?.trim()) console.log(r.stdout.trim());
  if (r.stderr?.trim()) console.error(r.stderr.trim());
  return r.status ?? 2;
}

const args = process.argv.slice(2);
if (args[0] === "--self-test") {
  const ok = validate(join(templates, "sample-diemtin-tight.json"), "diemtin_tight", "fhd_9x16");
  if (ok !== 0) { console.error("FAIL self-test: house sample must pass diemtin_tight"); process.exit(1); }
  // Negative control: the looser universal tech-news sample must FAIL the tight profile.
  const bad = validate(join(templates, "sample-tech-news.json"), "diemtin_tight", "fhd_9x16");
  if (bad === 0) { console.error("FAIL self-test: universal sample must not pass diemtin_tight"); process.exit(1); }
  console.log("OK safe-zone gate self-test: diemtin_tight pass + negative control fail");
  process.exit(0);
}

const file = args[0];
if (!file || file.startsWith("--")) {
  console.error("Usage: node scripts/safe-zone-gate.mjs <boxes-or-job.json> [--platform NAME] [--preset NAME] | --self-test");
  process.exit(2);
}
let platform = "diemtin_tight", preset = "fhd_9x16";
for (let i = 1; i < args.length; i += 2) {
  if (args[i] === "--platform" && args[i + 1]) platform = args[i + 1];
  else if (args[i] === "--preset" && args[i + 1]) preset = args[i + 1];
  else { console.error(`safe-zone gate: bad argument ${args[i]}`); process.exit(2); }
}
process.exit(validate(file, platform, preset));
