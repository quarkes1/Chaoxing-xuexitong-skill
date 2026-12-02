from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.filterPen import FilterPen
from math import sin
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import Image, ImageDraw, ImageFont, ImageChops
from handright import Template, handwrite
import argparse
import json
import re
import unicodedata
import sys
import tempfile

def outline(face, name):
    source = face.getGlyphSet()
    record = DecomposingRecordingPen(source)
    source[name].draw(record)
    return record

class HandwrittenShapePen(FilterPen):
    def __init__(self, out, char):
        super().__init__(out)
        self.phase = (ord(char) % 11) * 0.49
        self.slant = 0.14 + (ord(char) % 7) * 0.017
        self.width_factor = 0.95 + (ord(char) % 5) * 0.017

    def point(self, point):
        if point is None:
            return None
        x, y = point
        return (
            self.width_factor*x + self.slant*(y-260) + 11*sin(y/185+self.phase),
            y + 15*sin(x/154+y/870+self.phase) - 4,
        )

    def moveTo(self, point):
        self._outPen.moveTo(self.point(point))

    def lineTo(self, point):
        self._outPen.lineTo(self.point(point))

    def qCurveTo(self, *points):
        self._outPen.qCurveTo(*(self.point(point) for point in points))

    def curveTo(self, *points):
        self._outPen.curveTo(*(self.point(point) for point in points))

def add_outline(base, char, source_face, source_name, scale, dx, dy, advance, stylize=False):
    record = outline(source_face, source_name)
    transform = (scale, 0, 0, scale, dx, dy)
    glyph_pen = TTGlyphPen(None)
    bounds_pen = BoundsPen(None)
    for pen in (glyph_pen, bounds_pen):
        if stylize:
            pen = HandwrittenShapePen(pen, char)
        record.replay(TransformPen(pen, transform))
    if bounds_pen.bounds is None:
        raise ValueError(f"Empty source glyph for {char}")
    cmap = base.getBestCmap()
    name = cmap.get(ord(char), f"uni{ord(char):04X}")
    if ord(char) > 0xFFFF and not any(
        table.format == 12 and table.isUnicode() for table in base["cmap"].tables
    ):
        raise ValueError(f"Font cannot map supplemental character: {char} U+{ord(char):04X}")
    if name not in base["glyf"]:
        base.setGlyphOrder(base.getGlyphOrder() + [name])
    base["glyf"][name] = glyph_pen.glyph()
    base["hmtx"][name] = (round(advance), round(bounds_pen.bounds[0]))
    for subtable in base["cmap"].tables:
        if subtable.isUnicode() and (subtable.format == 12 or
                                     subtable.format == 4 and ord(char) <= 0xFFFF):
            subtable.cmap[ord(char)] = name

def build_font(content, font_dir, destination):
    original = font_dir / "李国夫手写体.ttf"
    original_pillow = ImageFont.truetype(str(original), 43)
    base = TTFont(original)
    base_map = base.getBestCmap()
    fallback = font_dir / "神韵英子楷书.ttf"
    handwriting = TTFont(fallback)
    handwriting_pillow = ImageFont.truetype(str(fallback), 43)
    supers = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ", "0123456789-+n"))
    subs = dict(zip("₀₁₂₃₄₅₆₇₈₉₋₊ₐₑₖₘₙₒₚₛₜₓᵧ", "0123456789-+aekmnopstxy"))
    handwritten_math = set("½<>[]|^°·′″") | {
        c for c in content if ord(c) >= 128 and (
            unicodedata.category(c) == "Sm" or "GREEK" in unicodedata.name(c, "")
        )
    }
    for char in sorted(set(content)):
        if char.isspace():
            continue
        if (char not in handwritten_math and char not in supers and char not in subs
            and ord(char) in base_map and original_pillow.getmask(char).getbbox()):
            continue
        if char in supers or char in subs:
            offset = 370 if char in supers else -155
            add_outline(base, char, base, base_map[ord((supers | subs)[char])], 0.65, -12, offset, 340)
            continue
        name = handwriting.getBestCmap().get(ord(char))
        if not name or not handwriting_pillow.getmask(char).getbbox():
            raise ValueError(f"No usable handwritten glyph for {char} U+{ord(char):04X}")
        scale = base["head"].unitsPerEm / handwriting["head"].unitsPerEm
        advance = handwriting["hmtx"][name][0]
        add_outline(base, char, handwriting, name, scale, 0, 0, advance * scale, stylize=True)
    base.save(destination)
    font = ImageFont.truetype(str(destination), 43)
    compiled_map = base.getBestCmap()
    missing = {c for c in content if not c.isspace() and (
        ord(c) not in compiled_map or not font.getmask(c).getbbox()
    )}
    if missing:
        raise ValueError(f"Missing or empty rendered glyphs: {sorted(missing)}")
    return font


WIDTH, HEIGHT = 1190, 1684
LEFT, RIGHT, TOP, LINE = 104, 92, 77, 59
PAPER = (255, 255, 252)
INK = (33, 55, 94)
HEADING = re.compile(r"(?m)^([0-9]+(?:-[0-9]+)?(?:[（(][0-9]+[）)])?)[ \t]*\n")


def load_answers(source):
    text = source.read_text(encoding="utf-8-sig").strip()
    text = text.translate(str.maketrans({"−": "-", "－": "-", "＝": "=", "＋": "+"}))
    matches = list(HEADING.finditer(text))
    if not matches or matches[0].start() != 0:
        raise ValueError("Start with a standalone question number followed by its answer")
    answers = {}
    for index, match in enumerate(matches):
        heading = match.group(1)
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        answer = text[match.end():end].strip()
        if not answer or heading in answers:
            raise ValueError(f"Empty or repeated answer for question {heading}")
        answers[heading] = answer
    return answers


def paginate(answers, wrapping):
    pages = []
    page_map = {}
    current = []
    capacity = 23
    for heading, answer in answers.items():
        lines = wrapping(f"{heading}\n{answer}").splitlines()
        room_after_separator = capacity - len(current) - 1
        fits_on_fresh_page = len(lines) <= capacity
        if current and (room_after_separator < 3 or (
            fits_on_fresh_page and len(lines) > room_after_separator
        )):
            pages.append(current)
            current = []
        if current:
            current.append("")
        page_map[heading] = []
        while lines:
            page_map[heading].append(f"page-{len(pages) + 1:03d}.jpg")
            room = capacity - len(current)
            current.extend(lines[:room])
            lines = lines[room:]
            if lines:
                pages.append(current)
                current = []
    if current:
        pages.append(current)
    return pages, page_map


def glyph_sheet(chars, font_path, target):
    font = ImageFont.truetype(str(font_path), 46)
    chars = sorted(chars)
    columns, cell_width, cell_height = 16, 67, 80
    rows = (len(chars) + columns - 1) // columns
    image = Image.new("RGB", (columns * cell_width, rows * cell_height), PAPER)
    draw = ImageDraw.Draw(image)
    for index, char in enumerate(chars):
        x = index % columns * cell_width
        y = index // columns * cell_height
        draw.text((x + 8, y + 7), char, fill=INK, font=font)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, format="PNG")


def main():
    parser = argparse.ArgumentParser(description="Render numbered answers as handwritten A4 JPG images")
    parser.add_argument("answers", type=Path)
    parser.add_argument("--handwriting-gen", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--glyph-sheet", type=Path)
    args = parser.parse_args()
    repo = args.handwriting_gen.resolve()
    backend = repo / "backend"
    if not (backend / "linebreak.py").is_file():
        parser.error("--handwriting-gen must name a local checkout with backend/linebreak.py")
    sys.path.insert(0, str(backend))
    from linebreak import break_lines

    if args.glyph_sheet and args.glyph_sheet.suffix.lower() != ".png":
        parser.error("--glyph-sheet must end in .png")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.glob("page-*.jpg")) or (output / "page-map.json").exists():
        parser.error("Use a new output directory for each render revision")

    answers = load_answers(args.answers)
    content = "\n".join(f"{key}\n{answer}" for key, answer in answers.items())
    chars = {char for char in content if not char.isspace()}
    font_dir = repo / "ttf_files"
    if not (font_dir / "李国夫手写体.ttf").is_file():
        font_dir = backend / "font_assets"

    with tempfile.TemporaryDirectory(prefix="xuexitong-font-") as temp:
        font_path = Path(temp) / "exercises.ttf"
        font = build_font(content, font_dir, font_path)

        def advance(char):
            left, _, right, _ = font.getbbox(char)
            return right - left + 2

        def wrapping(text):
            return break_lines(text, advance, WIDTH - LEFT - RIGHT - font.size - 26, word_margin=10)

        pages, page_map = paginate(answers, wrapping)
        paper = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
        ruling = ImageDraw.Draw(paper)
        for y in range(TOP + LINE + 5, HEIGHT - 58, LINE):
            ruling.line((79, y, WIDTH - 78, y), fill=(220, 228, 235), width=2)

        template = Template(
            background=paper, font=font, fill=INK, line_spacing=LINE,
            left_margin=LEFT, right_margin=RIGHT, top_margin=TOP,
            bottom_margin=86, word_spacing=2, line_spacing_sigma=0,
            font_size_sigma=1.6, word_spacing_sigma=1,
            perturb_x_sigma=1, perturb_y_sigma=1.4, perturb_theta_sigma=0.035,
            ink_depth_sigma=0,
        )

        rendered = []
        for index, lines in enumerate(pages, 1):
            images = list(handwrite("\n".join(lines), template, seed=106 + index))
            if len(images) != 1 or ImageChops.difference(images[0], paper).getbbox() is None:
                raise ValueError(f"Page {index} overflowed or was blank. Reflow long equations.")
            rendered.append(images[0])

        for index, image in enumerate(rendered, 1):
            path = output / f"page-{index:03d}.jpg"
            image.save(path, quality=95, subsampling=0, dpi=(144, 144))
            with Image.open(path) as saved:
                saved.verify()
            print(path)
        if args.glyph_sheet:
            glyph_sheet(chars, font_path, args.glyph_sheet)

    (output / "page-map.json").write_text(
        json.dumps(page_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
