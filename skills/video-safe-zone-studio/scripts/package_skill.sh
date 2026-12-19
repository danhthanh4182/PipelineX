#!/usr/bin/env bash
set -euo pipefail

skill_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
python=${SAFEZONE_PYTHON:-python3}
node_bin=${SAFEZONE_NODE:-node}
validator="$skill_dir/scripts/validate_safe_zone.py"
templates="$skill_dir/templates"
dist=${1:-$skill_dir/dist}
if [[ $# -gt 1 || $dist == --help || $dist == -h ]]; then
  printf 'Usage: %s [dist_dir | --smoke-only]\n' "$0"
  if [[ $# -gt 1 ]]; then
    exit 2
  fi
  exit 0
fi
command -v "$python" >/dev/null || { printf 'Không tìm thấy Python: %s\n' "$python" >&2; exit 2; }
command -v "$node_bin" >/dev/null || { printf 'Không tìm thấy Node.js: %s\n' "$node_bin" >&2; exit 2; }

check_boxes() {
  local file=$1 expected=$2 status=0
  shift 2
  "$python" "$validator" --boxes "$templates/$file" "$@" || status=$?
  if [[ $status != "$expected" ]]; then
    printf 'FAIL %s (exit %s, kỳ vọng %s)\n' "$file" "$status" "$expected" >&2
    exit 1
  fi
  printf 'PASS %s (validator exit %s)\n' "$file" "$status"
}

check_boxes sample-boxes-valid.json 0 universal --preset fhd_9x16
check_boxes sample-boxes-violation.json 1 universal --preset fhd_9x16
check_boxes sample-tech-news.json 0 universal --preset fhd_9x16
check_boxes sample-diemtin-tight.json 0 diemtin_tight --preset fhd_9x16
check_boxes sample-tech-news.json 1 diemtin_tight --preset fhd_9x16
check_boxes sample-tech-news-shopee.json 0 shopee_video --preset fhd_9x16
check_boxes sample-youtube-16x9.json 0

"$python" - "$templates/campaign-props.json" <<'PY'
import json
from pathlib import Path
import sys

props = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
for key in ("brand", "headline", "subline", "ctaText"):
    if not isinstance(props.get(key), str) or not props[key].strip():
        sys.exit(f"FAIL campaign-props.json: {key} cần một chuỗi khác rỗng")
if props.get("modes") != ["framed", "frameless"] or type(props.get("showGuideOverlay")) is not bool:
    sys.exit("FAIL campaign-props.json: cần hai mode và showGuideOverlay kiểu boolean")
ids = {box["id"] for box in props["boxes"]}
if not {"headline", "subline", "ctaText"} <= ids:
    sys.exit("FAIL campaign-props.json: thiếu box cho headline, subline hoặc CTA")
PY
check_boxes campaign-props.json 0
SAFEZONE_PYTHON="$python" "$node_bin" "$skill_dir/scripts/pipelinex_adapter.mjs" \
  "$templates/pipelinex-job.sample.json" --check
printf 'PASS pipelinex-job.sample.json (adapter gate)\n'

if [[ $dist == --smoke-only ]]; then
  exit 0
fi

"$python" - "$skill_dir" "$dist" <<'PY'
from pathlib import Path
import stat
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root, dist = (Path(arg).resolve() for arg in sys.argv[1:])
files = (
    "SKILL.md",
    "references/safe-zones.json", "references/prompts.md",
    "assets/safe-zone-framed.svg", "assets/safe-zone-frameless.svg",
    "templates/sample-boxes-valid.json", "templates/sample-boxes-violation.json",
    "templates/sample-tech-news.json", "templates/sample-tech-news-shopee.json",
    "templates/sample-diemtin-tight.json",
    "templates/sample-youtube-16x9.json", "templates/campaign-props.json",
    "templates/pipelinex-job.sample.json",
    "scripts/validate_safe_zone.py", "scripts/render_dual.sh",
    "scripts/pipelinex_adapter.mjs", "scripts/package_skill.sh",
)
dist.mkdir(parents=True, exist_ok=True)
target = dist / f"{root.name}.zip"
with NamedTemporaryFile(dir=dist, prefix=".safezone-", suffix=".zip", delete=False) as temporary:
    archive = Path(temporary.name)
try:
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zipped:
        for relative in files:
            source = root / relative
            info = ZipInfo.from_file(source, f"{root.name}/{relative}")
            info.create_system = 3
            mode = 0o755 if source.suffix in (".sh", ".py", ".mjs") and source.parent.name == "scripts" else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            zipped.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
    archive.replace(target)
finally:
    archive.unlink(missing_ok=True)
print(f"Packaged: {target}")
PY
