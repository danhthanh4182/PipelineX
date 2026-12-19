#!/usr/bin/env python3
"""Resolve canvas geometry, validate boxes, and build matching render guides."""

import argparse
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction
import json
from pathlib import Path
import re
import sys


CONFIG = Path(__file__).resolve().parents[1] / "references" / "safe-zones.json"


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h


@dataclass(frozen=True)
class Layout:
    width: int
    height: int
    platform: str
    safe: Rect
    frame: Rect | None
    stroke: int
    radius: int
    guide_stroke: int
    watermark: Rect | None = None
    end_screen: Rect | None = None
    end_seconds: int = 0

    @property
    def size(self) -> str:
        return f"{self.width}x{self.height}"

    def summary(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "size": self.size,
            "platform": self.platform,
            "safeZone": asdict(self.safe),
            "frame": asdict(self.frame) if self.frame else None,
            "stroke": self.stroke,
            "radius": self.radius,
            "watermark": asdict(self.watermark) if self.watermark else None,
            "endScreenZone": asdict(self.end_screen) if self.end_screen else None,
            "endScreenSeconds": self.end_seconds,
        }


def reject_constant(value: str) -> None:
    raise ValueError(f"Giá trị JSON không hữu hạn: {value}")


def read_json(path: str):
    if path == "-":
        raw = sys.stdin.buffer.read().decode("utf-8-sig")
    else:
        raw = Path(path).read_text(encoding="utf-8-sig")
    return json.loads(raw, parse_float=Decimal, parse_constant=reject_constant)


def dimensions(value: str) -> tuple[int, int]:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+[xX][0-9]+", value):
        raise ValueError("Kích thước phải có dạng WxH, ví dụ 1080x1920.")
    width, height = map(int, value.lower().split("x"))
    if width < 2 or height < 2:
        raise ValueError("Mỗi chiều của canvas phải có ít nhất 2 px.")
    return width, height


def pixels(ratio: Decimal, span: int) -> int:
    return int((ratio * span).to_integral_value(rounding=ROUND_HALF_UP))


def safe_rect(margins: dict, width: int, height: int) -> Rect:
    x = pixels(margins["left"], width)
    y = pixels(margins["top"], height)
    return Rect(x, y, width - x - pixels(margins["right"], width),
                height - y - pixels(margins["bottom"], height))


def resolve_layout(config: dict, preset: str | None, size: str | None,
                   platform: str | None) -> Layout:
    if size is not None:
        width, height = dimensions(size)
    else:
        preset = "fhd_9x16" if preset is None else preset
        if not isinstance(preset, str) or preset not in config["presets"]:
            raise ValueError(f"Preset {preset!r} không hợp lệ. Chọn {', '.join(config['presets'])}.")
        width = config["presets"][preset]["width"]
        height = config["presets"][preset]["height"]
    width -= width % 2
    height -= height % 2

    landscape = width >= height
    family = "platforms_16x9" if landscape else "platforms_9x16"
    profiles = config[family]
    if platform is None:
        platform = "youtube_16x9" if landscape else "universal"
    if not isinstance(platform, str) or platform not in profiles:
        raise ValueError(f"Platform {platform!r} không dùng được cho {width}x{height}. "
                         f"Chọn {', '.join(profiles)}.")

    safe = safe_rect(profiles[platform], width, height)
    watermark = end_screen = None
    end_seconds = 0
    if landscape:
        youtube = config["youtube_landscape"]
        reserve = youtube["watermark_reserve"]
        x, y = pixels(reserve["left"], width), pixels(reserve["top"], height)
        watermark = Rect(x, y, pixels(reserve["right"], width) - x,
                         pixels(reserve["bottom"], height) - y)
        end_screen = safe_rect(profiles["youtube_endscreen_safe"], width, height)
        end_seconds = youtube["end_screen_seconds"]

    style = config["frame_ratios_of_short_edge"]
    short_edge = min(width, height)
    stroke = max(1, pixels(style["stroke"], short_edge))
    guide_stroke = max(1, pixels(style["guide_stroke"], short_edge))
    # A permanent YouTube picture frame clears the stricter end-screen rectangle.
    frame_area = end_screen or safe
    frame = None
    radius = 0
    if min(frame_area.w, frame_area.h) >= 3:
        inset_x = min(max(1, pixels(style["inset_x"], short_edge)), (frame_area.w - 1) // 2)
        inset_y = min(max(1, pixels(style["inset_y"], short_edge)), (frame_area.h - 1) // 2)
        frame = Rect(frame_area.x + inset_x, frame_area.y + inset_y,
                     frame_area.w - 2 * inset_x, frame_area.h - 2 * inset_y)
        stroke = min(stroke, max(1, min(frame.w, frame.h) // 2))
        radius = min(pixels(style["radius"], short_edge), (min(frame.w, frame.h) - 1) // 2)
        if radius <= stroke:
            radius = 0
    return Layout(width, height, platform, safe, frame, stroke, radius, guide_stroke,
                  watermark, end_screen, end_seconds)


def box_document(value) -> dict:
    if isinstance(value, list):
        return {"boxes": value}
    if not isinstance(value, dict):
        raise ValueError("Đầu vào phải là danh sách box hoặc một đối tượng JSON có boxes.")
    return value


def read_boxes(path: str) -> dict:
    document = box_document(read_json(path))
    if "boxesFile" in document:
        reference = document["boxesFile"]
        if "boxes" in document or path == "-" or not isinstance(reference, str) or not reference.strip():
            raise ValueError("boxesFile cần một đường dẫn trong file JSON và dùng riêng với boxes.")
        referenced = box_document(read_json(str(Path(path).parent / reference)))
        if "boxesFile" in referenced:
            raise ValueError("boxesFile phải trỏ trực tiếp đến danh sách hoặc đối tượng có boxes.")
        if "preset" in document or "size" in document:
            referenced.pop("preset", None)
            referenced.pop("size", None)
        document = {**referenced, **document}
    if not isinstance(document.get("boxes"), list):
        raise ValueError("boxes phải là một mảng JSON.")
    if "preset" in document and "size" in document:
        raise ValueError("Chọn một trong preset và size trong JSON.")
    return document


def number(value, label: str) -> Fraction:
    if type(value) is int or (isinstance(value, Decimal) and value.is_finite()):
        return Fraction(value)
    raise ValueError(f"{label} phải là số JSON hữu hạn.")


def brief(value: Fraction) -> str:
    return format(Decimal(value.numerator) / Decimal(value.denominator), ".8g")


def validate_boxes(boxes: list, layout: Layout, duration: Fraction | None,
                   source_size: str | None) -> list[str]:
    width, height = layout.width, layout.height
    scale_x = scale_y = Fraction(1)
    if source_size is not None:
        source_w, source_h = dimensions(source_size)
        if (source_w >= source_h) != (width >= height):
            raise ValueError("Canvas gốc và canvas xuất phải cùng hướng để quy đổi box.")
        scale_x, scale_y = Fraction(width, source_w), Fraction(height, source_h)

    issues = []
    for index, box in enumerate(boxes, start=1):
        if not isinstance(box, dict) or not isinstance(box.get("id"), str) or not box["id"].strip():
            raise ValueError(f"Box thứ {index} cần một id dạng chuỗi khác rỗng.")
        name = box["id"]
        x, y, w, h = (number(box.get(key), f"{name}.{key}") for key in ("x", "y", "w", "h"))
        if w <= 0 or h <= 0:
            raise ValueError(f"{name}: w và h phải lớn hơn 0.")
        left, top = x * scale_x, y * scale_y
        right, bottom = (x + w) * scale_x, (y + h) * scale_y

        if "start" in box or "end" in box:
            start = number(box.get("start"), f"{name}.start")
            end = number(box.get("end"), f"{name}.end")
            if duration is None or not 0 <= start < end <= duration:
                raise ValueError(f"{name}: cần 0 ≤ start < end ≤ durationSeconds, tính bằng giây.")
        else:
            end = duration

        zone = layout.safe
        scope = "Safe Zone"
        if layout.end_screen and (end is None or end > max(0, duration - layout.end_seconds)):
            zone = layout.end_screen
            scope = f"Safe Zone End Screen ({layout.end_seconds} giây cuối)"

        edges = (
            ("trái", zone.x - left, width, zone.x, "ngang"),
            ("phải", right - zone.right, width, zone.right, "ngang"),
            ("trên", zone.y - top, height, zone.y, "dọc"),
            ("dưới", bottom - zone.bottom, height, zone.bottom, "dọc"),
        )
        for side, excess, span, limit, axis in edges:
            if excess > 0:
                issues.append(f"{name}: vượt biên {side} {scope} {brief(excess)} px "
                              f"(tỷ lệ {brief(excess / span)} theo chiều {axis}, giới hạn {limit}).")

        mark = layout.watermark
        if mark:
            overlap_w = min(right, mark.right) - max(left, mark.x)
            overlap_h = min(bottom, mark.bottom) - max(top, mark.y)
            if overlap_w > 0 and overlap_h > 0:
                issues.append(f"{name}: giao watermark góc dưới phải "
                              f"{brief(overlap_w)} × {brief(overlap_h)} px "
                              f"(tỷ lệ {brief(overlap_w / width)} × {brief(overlap_h / height)}).")
    return issues


def svg_rect(rect: Rect, style: str) -> str:
    return f'<rect x="{rect.x}" y="{rect.y}" width="{rect.w}" height="{rect.h}" {style}/>'


def write_guides(layout: Layout, directory: Path) -> None:
    frame = layout.frame
    if frame is None:
        raise ValueError("Canvas quá nhỏ để vẽ khung bên trong Safe Zone.")
    directory.mkdir(parents=True, exist_ok=True)
    safe = layout.safe
    width, height = layout.width, layout.height
    guide = layout.guide_stroke
    zones = [
        f'<path fill="#f03f62" fill-opacity=".22" fill-rule="evenodd" '
        f'd="M0 0H{width}V{height}H0Z M{safe.x} {safe.y}H{safe.right}V{safe.bottom}H{safe.x}Z"/>',
        svg_rect(safe, f'fill="none" stroke="#35f683" stroke-width="{guide}" '
                       f'stroke-dasharray="{4 * guide} {3 * guide}"'),
    ]
    if layout.end_screen and layout.watermark:
        zones.extend([
            svg_rect(layout.watermark, 'fill="#f03f62" fill-opacity=".36"'),
            svg_rect(layout.end_screen, f'fill="none" stroke="#ffbe44" stroke-width="{guide}" '
                                         f'stroke-dasharray="{3 * guide} {3 * guide}"'),
        ])
    if layout.platform == "reels_ig":
        for crop_height, color in ((width, "#50d4ff"), ((width * 4 + 1) // 3, "#bd9bff")):
            if crop_height <= height:
                crop = Rect(0, (height - crop_height) // 2, width, crop_height)
                zones.append(svg_rect(crop, f'fill="none" stroke="{color}" stroke-width="{guide}" '
                                            f'stroke-dasharray="{2 * guide} {3 * guide}"'))

    stroke = layout.stroke
    half = stroke / 2
    outline = (f'<rect x="{frame.x + half:g}" y="{frame.y + half:g}" '
               f'width="{frame.w - stroke}" height="{frame.h - stroke}" '
               f'rx="{max(0, layout.radius - half):g}" fill="none" '
               f'stroke="#fff" stroke-opacity=".92" stroke-width="{stroke}"/>')
    for mode, added in (("framed", [outline]), ("frameless", [])):
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title details">',
            f'  <title id="title">{layout.platform} {layout.size} — {mode}</title>',
            '  <desc id="details">Đỏ là vùng UI, xanh lá là Safe Zone. '
            'Viền trắng là khung, vàng là vùng End Screen; xanh lam và tím là crop lưới Reels.</desc>',
            *(f"  {line}" for line in zones + added),
            "</svg>",
        ]
        (directory / f"safe-zone-{mode}.svg").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def write_corners(path: Path, frame: Rect, radius: int, stroke: int) -> tuple[int, int]:
    # YUV 4:2:0 places overlays on even coordinates. Padding keeps arcs on the exact pixel grid.
    pad_x, pad_y = frame.x % 2, frame.y % 2
    width, height = frame.w + pad_x, frame.h + pad_y
    width += width % 2
    height += height % 2
    blank = bytes(4 * width)
    outer = (8 * radius) ** 2
    inner = (8 * (radius - stroke)) ** 2
    rows = []
    for y in range(radius):
        tile = []
        for x in range(radius):
            coverage = sum(
                inner <= (8 * (radius - x) - u) ** 2 + (8 * (radius - y) - v) ** 2 < outer
                for u in (1, 3, 5, 7) for v in (1, 3, 5, 7)
            )
            tile.append(bytes((255, 255, 255, round(235 * coverage / 16))))
        rows.append(blank[:4 * pad_x] + b"".join(tile) + blank[:4 * (frame.w - 2 * radius)]
                    + b"".join(reversed(tile)) + blank[:4 * (width - frame.w - pad_x)])
    with path.open("wb") as output:
        output.write(f"P7\nWIDTH {width}\nHEIGHT {height}\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n".encode("ascii"))
        output.write(blank * pad_y)
        output.writelines(rows)
        for _ in range(frame.h - 2 * radius):
            output.write(blank)
        output.writelines(reversed(rows))
        output.write(blank * (height - frame.h - pad_y))
    return frame.x - pad_x, frame.y - pad_y


def drawbox(rect: Rect, color: str, thickness: int | str) -> str:
    return (f"drawbox=x={rect.x}:y={rect.y}:w={rect.w}:h={rect.h}:"
            f"color={color}:t={thickness}")


def write_render_plan(layout: Layout, directory: Path) -> None:
    frame, radius, stroke = layout.frame, layout.radius, layout.stroke
    if frame is None:
        raise ValueError("Canvas quá nhỏ để vẽ khung bên trong Safe Zone.")
    width, height = layout.width, layout.height
    # Fit the source's display aspect ratio (including SAR), then crop the center.
    # Convert full-range sources, including Remotion output, to limited-range 4:2:0.
    dar = "if(gt(sar,0),dar,iw/ih)"
    fit = (f"scale=w='max({width},2*ceil({height}*{dar}/2))':"
           f"h='max({height},2*ceil({width}/{dar}/2))':flags=bicubic:out_range=tv,"
           f"setsar=1,crop={width}:{height},format=yuv420p")
    graph = [f"[0:V:0]{fit},split=2[clean][border_base]"]
    white = "white@0.92"
    if radius:
        horizontal = frame.w - 2 * radius
        vertical = frame.h - 2 * radius
        segments = (
            Rect(frame.x + radius, frame.y, horizontal, stroke),
            Rect(frame.x + radius, frame.bottom - stroke, horizontal, stroke),
            Rect(frame.x, frame.y + radius, stroke, vertical),
            Rect(frame.right - stroke, frame.y + radius, stroke, vertical),
        )
        strokes = ",".join(drawbox(segment, white, "fill") for segment in segments)
        x, y = write_corners(directory / "corners.pam", frame, radius, stroke)
        graph.append(f"[border_base]{strokes}[straight]")
        graph.append(f"[straight][1:v:0]overlay=x={x}:y={y}:eof_action=repeat[outlined]")
    else:
        graph.append(f"[border_base]{drawbox(frame, white, stroke)}[outlined]")
    graph.append("[outlined]split=2[framed][debug_base]")

    guides = [drawbox(layout.safe, "0x35F683@0.85", layout.guide_stroke)]
    if layout.watermark and layout.end_screen:
        if layout.end_screen != layout.safe:
            guides.append(drawbox(layout.end_screen, "0xFFBE44@0.85", layout.guide_stroke))
        guides.append(drawbox(layout.watermark, "0xF03F62@0.85", layout.guide_stroke))
    graph.append("[debug_base]" + ",".join(guides) + "[debug]")
    (directory / "filter.txt").write_text(";\n".join(graph) + "\n", encoding="ascii", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", nargs="?", help="Profile mặc định theo hướng canvas.")
    canvas = parser.add_mutually_exclusive_group()
    canvas.add_argument("--preset")
    canvas.add_argument("--size", metavar="WxH")
    parser.add_argument("--boxes", default="-", metavar="FILE", help="Mặc định đọc JSON qua stdin.")
    parser.add_argument("--from-size", metavar="WxH", help="Kích thước gốc của các box.")
    parser.add_argument("--duration", metavar="SECONDS")
    parser.add_argument("--json", action="store_true", help="In kết quả máy đọc được khi PASS.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--geometry", action="store_true", help="In hình học mà không đọc box.")
    mode.add_argument("--guides", metavar="DIR", help="Tạo cặp SVG cho canvas đã chọn.")
    mode.add_argument("--render-plan", metavar="DIR", help=argparse.SUPPRESS)
    args = parser.parse_args()

    try:
        config = read_json(str(CONFIG))
        document = {} if args.geometry or args.guides or args.render_plan else read_boxes(args.boxes)
        preset, size = args.preset, args.size
        if preset is None and size is None:
            preset, size = document.get("preset"), document.get("size")
        platform = args.platform if args.platform is not None else document.get("platform")
        layout = resolve_layout(config, preset, size, platform)
        if args.geometry:
            print(json.dumps(layout.summary()))
            return 0
        if args.guides:
            write_guides(layout, Path(args.guides))
            print(f"OK: SVG {layout.platform} {layout.size} → {args.guides}")
            return 0
        if args.render_plan:
            write_render_plan(layout, Path(args.render_plan))
            print(f"{layout.width} {layout.height} {layout.platform}")
            return 0

        duration = Decimal(args.duration) if args.duration is not None else document.get("durationSeconds")
        if duration is not None:
            duration = number(duration, "durationSeconds")
            if duration <= 0:
                raise ValueError("durationSeconds phải lớn hơn 0.")
        source = args.from_size if args.from_size is not None else document.get("sourceSize")
        boxes = document["boxes"]
        issues = validate_boxes(boxes, layout, duration, source)
        if issues:
            print("\n".join(issues), file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({**layout.summary(), "checkedBoxes": len(boxes)}))
        else:
            print(f"OK: {len(boxes)} box trong Safe Zone {layout.platform} ({layout.size}).")
        return 0
    except (OSError, ValueError, InvalidOperation) as error:
        print(f"Lỗi đầu vào: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
