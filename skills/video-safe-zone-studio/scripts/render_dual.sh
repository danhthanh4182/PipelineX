#!/usr/bin/env bash
set -euo pipefail

if [[ $# == 0 || $1 == --help || $1 == -h ]]; then
  printf 'Usage: %s input.mp4 [output_dir] [platform] [--preset NAME | --size WxH]\n' "$0"
  if [[ $# == 0 ]]; then
    exit 2
  fi
  exit 0
fi

input=$1
shift
outdir=./out
platform=
if [[ $# -gt 0 && $1 != --* ]]; then
  outdir=$1
  shift
fi
if [[ $# -gt 0 && $1 != --* ]]; then
  platform=$1
  shift
fi

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
python=${SAFEZONE_PYTHON:-python3}
ffmpeg=${SAFEZONE_FFMPEG:-ffmpeg}
command -v "$python" >/dev/null || { printf 'Không tìm thấy Python: %s\n' "$python" >&2; exit 2; }
command -v "$ffmpeg" >/dev/null || { printf 'Không tìm thấy FFmpeg: %s\n' "$ffmpeg" >&2; exit 2; }
[[ -f $input ]] || { printf 'Không tìm thấy video: %s\n' "$input" >&2; exit 2; }

mkdir -p -- "$outdir"
outdir=$(cd -- "$outdir" && pwd)
stage="$outdir/.safezone-render.lock"
if ! mkdir -- "$stage"; then
  printf 'Thư mục đang render hoặc còn lock từ phiên trước: %s\n' "$stage" >&2
  exit 2
fi

size=
publishing=0
cleanup() {
  local status=$? kind name keep=0
  trap - EXIT
  if [[ -n $size ]]; then
    for kind in frameless framed debug; do
      name="${kind}_${size}.mp4"
      if [[ $status != 0 && $publishing == 1 ]]; then
        if [[ -f $stage/previous-$name ]]; then
          mv -f -- "$stage/previous-$name" "$outdir/$name" || keep=1
        elif [[ ! -e $stage/$name ]]; then
          rm -f -- "$outdir/$name" || keep=1
        fi
      fi
      if [[ $keep == 0 ]]; then
        rm -f -- "$stage/$name" "$stage/previous-$name" || keep=1
      fi
    done
  fi
  if [[ $keep == 0 ]]; then
    rm -f -- "$stage/filter.txt" "$stage/corners.pam" && rmdir -- "$stage" || keep=1
  fi
  if [[ $keep == 1 ]]; then
    printf 'Còn file tạm hoặc bản cũ trong %s\n' "$stage" >&2
    exit 2
  fi
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if [[ -n $platform ]]; then
  set -- "$platform" "$@"
fi
geometry=$("$python" "$script_dir/validate_safe_zone.py" "$@" --render-plan "$stage")
read -r width height platform <<< "$geometry"
size="${width}x${height}"

encode_preset=medium
if (( width * height >= 8000000 )); then
  encode_preset=veryfast
fi
encode_preset=${SAFEZONE_X264_PRESET:-$encode_preset}
threads=${SAFEZONE_THREADS:-2}
if [[ ! $threads =~ ^[1-9][0-9]*$ ]]; then
  printf 'SAFEZONE_THREADS phải là số nguyên dương.\n' >&2
  exit 2
fi

ffmpeg_inputs=(-threads "$threads" -i "$input")
if [[ -f $stage/corners.pam ]]; then
  ffmpeg_inputs+=(-f image2 -pattern_type none -i "$stage/corners.pam")
fi
video=(-c:v libx264 -pix_fmt yuv420p -threads:v "$threads" -movflags +faststart)
delivery=(-preset "$encode_preset" -crf 18 -map '0:a:0?' -c:a aac -b:a 192k)

"$ffmpeg" -hide_banner -loglevel warning -nostdin -y -filter_complex_threads "$threads" \
  "${ffmpeg_inputs[@]}" -filter_complex "$(cat -- "$stage/filter.txt")" \
  -map '[clean]' "${video[@]}" "${delivery[@]}" "$stage/frameless_${size}.mp4" \
  -map '[framed]' "${video[@]}" "${delivery[@]}" "$stage/framed_${size}.mp4" \
  -map '[debug]' "${video[@]}" -preset ultrafast -crf 23 -an "$stage/debug_${size}.mp4"

for kind in frameless framed debug; do
  name="${kind}_${size}.mp4"
  [[ -s $stage/$name ]] || { printf 'Thiếu đầu ra: %s\n' "$name" >&2; exit 2; }
  if [[ -L $outdir/$name || ( -e $outdir/$name && ! -f $outdir/$name ) ]]; then
    printf 'Đường dẫn đầu ra không phải file thường: %s\n' "$outdir/$name" >&2
    exit 2
  fi
done

publishing=1
for kind in frameless framed debug; do
  name="${kind}_${size}.mp4"
  if [[ -f $outdir/$name ]]; then
    mv -- "$outdir/$name" "$stage/previous-$name"
  fi
  mv -- "$stage/$name" "$outdir/$name"
done

printf 'OK [%s]\n' "$platform"
printf '%s\n' "$outdir/frameless_${size}.mp4" "$outdir/framed_${size}.mp4" "$outdir/debug_${size}.mp4"
