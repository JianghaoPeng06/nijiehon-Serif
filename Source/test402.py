from __future__ import annotations

import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

FONT_FILES = (
    "nijiehon-Serif-Roman.ttf",
    "nijiehon-Serif-Italic.ttf",
)

AXES_CASES = (
    {"wght": 400, "opsz": 16},
    {"wght": 800, "opsz": 48},
)

DIGITS = "0123456789"


def shape_text(
    hb_font: hb.Font,
    glyph_order: list[str],
    text: str,
    features: dict[str, bool] | None = None,
) -> tuple[list[str], list[int], list[object]]:
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, features or {})
    gids = [info.codepoint for info in buf.glyph_infos]
    names = [glyph_order[gid] for gid in gids]
    positions = list(buf.glyph_positions)
    return names, gids, positions


def check_fvar_axes(tt: TTFont, font_name: str, errors: list[str]) -> None:
    if "fvar" not in tt:
        errors.append(f"{font_name}: missing fvar table")
        return
    axes = {axis.axisTag: (axis.minValue, axis.maxValue) for axis in tt["fvar"].axes}
    for case in AXES_CASES:
        for tag, value in case.items():
            if tag not in axes:
                errors.append(f"{font_name}: missing axis '{tag}' in fvar")
            else:
                lo, hi = axes[tag]
                if not (lo <= value <= hi):
                    errors.append(
                        f"{font_name}: axis '{tag}' value {value} out of range [{lo}, {hi}]"
                    )


def check_frac(
    hb_font: hb.Font,
    glyph_order: list[str],
    cmap: dict[int, str],
    ctx: str,
    errors: list[str],
) -> None:
    slash_glyph = cmap.get(ord("/"))
    if slash_glyph is None:
        errors.append(f"{ctx} [frac]: '/' missing from cmap")
        return
    frac_slash_glyph = cmap.get(0x2044)

    for sample in ("2026/12/27", "1/2/3"):
        base_names, _, _ = shape_text(hb_font, glyph_order, sample, {"frac": False})
        frac_names, _, _ = shape_text(hb_font, glyph_order, sample, {"frac": True})
        if frac_names != base_names:
            errors.append(
                f"{ctx} [frac]: '{sample}' was altered by frac: base={base_names}, frac={frac_names}"
            )
            continue
        slash_indices = [i for i, ch in enumerate(sample) if ch == "/"]
        if len(frac_names) != len(sample) or any(
            frac_names[i] != slash_glyph for i in slash_indices
        ):
            errors.append(
                f"{ctx} [frac]: '{sample}' did not preserve regular slash '{slash_glyph}': {frac_names}"
            )
        if frac_slash_glyph and frac_slash_glyph != slash_glyph and frac_slash_glyph in frac_names:
            errors.append(
                f"{ctx} [frac]: '{sample}' unexpectedly contains fraction slash '{frac_slash_glyph}': {frac_names}"
            )

    base_names, _, _ = shape_text(hb_font, glyph_order, "13/16", {"frac": False})
    frac_names, frac_gids, frac_pos = shape_text(hb_font, glyph_order, "13/16", {"frac": True})
    if frac_names == base_names:
        errors.append(f"{ctx} [frac]: '13/16' was not converted by frac: {frac_names}")
        return

    if len(frac_names) == 5 and len(base_names) == 5:
        n1, n3, fslash, d1, d6 = frac_names
        if n1 == base_names[0] or n3 == base_names[1]:
            errors.append(
                f"{ctx} [frac]: '13/16' numerator not converted: base={base_names}, frac={frac_names}"
            )
        if fslash == slash_glyph:
            errors.append(
                f"{ctx} [frac]: '13/16' slash not converted to fraction slash: {frac_names}"
            )
        elif frac_slash_glyph and fslash != frac_slash_glyph and "frac" not in fslash.lower():
            errors.append(
                f"{ctx} [frac]: '13/16' middle glyph '{fslash}' does not match fraction slash '{frac_slash_glyph}'"
            )
        if d1 == base_names[3] or d6 == base_names[4]:
            errors.append(
                f"{ctx} [frac]: '13/16' denominator not converted: base={base_names}, frac={frac_names}"
            )
        if n1 == d1:
            errors.append(
                f"{ctx} [frac]: '13/16' numerator '1' and denominator '1' share glyph '{n1}': {frac_names}"
            )
        ext_n1 = hb_font.get_glyph_extents(frac_gids[0])
        ext_d1 = hb_font.get_glyph_extents(frac_gids[3])
        if ext_n1 is not None and ext_d1 is not None:
            top_n1 = frac_pos[0].y_offset + ext_n1.y_bearing
            top_d1 = frac_pos[3].y_offset + ext_d1.y_bearing
            if top_n1 <= top_d1:
                errors.append(
                    f"{ctx} [frac]: '13/16' numerator top ({top_n1}) is not higher than denominator top ({top_d1})"
                )
    elif len(frac_names) == 1 and frac_names[0] not in base_names:
        pass
    else:
        errors.append(
            f"{ctx} [frac]: unexpected glyph count for '13/16': base={base_names}, frac={frac_names}"
        )


def check_f_liga(
    hb_font: hb.Font,
    glyph_order: list[str],
    cmap: dict[int, str],
    ctx: str,
    errors: list[str],
) -> None:
    f_glyph = cmap.get(ord("f"))
    if f_glyph is None:
        errors.append(f"{ctx} [liga]: 'f' missing from cmap")
        return

    expected_default = ["f.join", "f.join", "f.join", "f.join", "f_f"]
    default_names, _, _ = shape_text(hb_font, glyph_order, "ffffff")
    if default_names != expected_default:
        errors.append(
            f"{ctx} [liga]: default 'ffffff' expected {expected_default}, got {default_names}"
        )

    expected_noliga = [f_glyph] * 6
    noliga_names, _, _ = shape_text(hb_font, glyph_order, "ffffff", {"liga": False})
    if noliga_names != expected_noliga:
        errors.append(
            f"{ctx} [liga]: liga=0 'ffffff' expected {expected_noliga}, got {noliga_names}"
        )


def check_e_ss02(
    hb_font: hb.Font,
    glyph_order: list[str],
    cmap: dict[int, str],
    ctx: str,
    errors: list[str],
) -> None:
    e_glyph = cmap.get(ord("e"))
    if e_glyph is None:
        errors.append(f"{ctx} [ss02]: 'e' missing from cmap")
        return

    default_names, _, _ = shape_text(hb_font, glyph_order, "e")
    if default_names != [e_glyph] or default_names == ["e.flat"]:
        errors.append(
            f"{ctx} [ss02]: default 'e' expected ['{e_glyph}'] (not 'e.flat'), got {default_names}"
        )

    ss02_names, _, _ = shape_text(hb_font, glyph_order, "e", {"ss02": True})
    if ss02_names != ["e.flat"]:
        errors.append(
            f"{ctx} [ss02]: ss02=1 'e' expected ['e.flat'], got {ss02_names}"
        )

    ss02_off_names, _, _ = shape_text(hb_font, glyph_order, "e", {"ss02": False})
    if ss02_off_names != default_names:
        errors.append(
            f"{ctx} [ss02]: ss02=0 'e' expected {default_names}, got {ss02_off_names}"
        )


def check_figures(
    hb_font: hb.Font,
    glyph_order: list[str],
    ctx: str,
    errors: list[str],
) -> None:
    def_names, def_gids, def_pos = shape_text(hb_font, glyph_order, DIGITS)
    lnum_names, lnum_gids, lnum_pos = shape_text(hb_font, glyph_order, DIGITS, {"lnum": True})
    lnum_off_names, _, _ = shape_text(hb_font, glyph_order, DIGITS, {"lnum": False})

    if len(def_names) != 10 or len(lnum_names) != 10:
        errors.append(
            f"{ctx} [lnum]: expected 10 glyphs for '{DIGITS}', got default={def_names}, lnum={lnum_names}"
        )
        return

    if lnum_off_names != def_names:
        errors.append(
            f"{ctx} [lnum]: lnum=0 '{DIGITS}' differs from default: default={def_names}, lnum=0={lnum_off_names}"
        )

    unchanged = [DIGITS[i] for i in range(10) if def_names[i] == lnum_names[i]]
    if unchanged:
        errors.append(
            f"{ctx} [lnum]: digits did not switch under lnum=1: {unchanged} "
            f"(default={def_names}, lnum={lnum_names})"
        )

    def glyph_bounds(gid: int, pos: object) -> tuple[int, int] | None:
        ext = hb_font.get_glyph_extents(gid)
        if ext is None:
            return None
        top = pos.y_offset + ext.y_bearing
        bottom = top + ext.height
        return top, bottom

    def_bounds = [glyph_bounds(g, p) for g, p in zip(def_gids, def_pos)]
    lnum_bounds = [glyph_bounds(g, p) for g, p in zip(lnum_gids, lnum_pos)]
    if all(b is not None for b in def_bounds) and all(b is not None for b in lnum_bounds):
        for idx in (0, 1, 2):
            if def_bounds[idx][0] >= lnum_bounds[idx][0]:
                errors.append(
                    f"{ctx} [lnum]: default '{DIGITS[idx]}' top ({def_bounds[idx][0]}) "
                    f"is not lower than lnum top ({lnum_bounds[idx][0]})"
                )
        if def_bounds[9][1] >= lnum_bounds[9][1]:
            errors.append(
                f"{ctx} [lnum]: default '9' bottom ({def_bounds[9][1]}) "
                f"does not descend below lnum bottom ({lnum_bounds[9][1]})"
            )
        def_desc_min = min(def_bounds[i][1] for i in (3, 4, 5, 7, 9))
        lnum_desc_min = min(lnum_bounds[i][1] for i in (3, 4, 5, 7, 9))
        if def_desc_min >= lnum_desc_min:
            errors.append(
                f"{ctx} [lnum]: default oldstyle descenders min bottom ({def_desc_min}) "
                f"is not lower than lnum ({lnum_desc_min})"
            )
        def_height_spread = def_bounds[6][0] - def_bounds[0][0]
        lnum_height_spread = abs(lnum_bounds[6][0] - lnum_bounds[0][0])
        if def_height_spread <= lnum_height_spread:
            errors.append(
                f"{ctx} [lnum]: default figure height spread (6 vs 0: {def_height_spread}) "
                f"is not greater than lnum ({lnum_height_spread})"
            )


def run_regression(font_dir: Path) -> list[str]:
    errors: list[str] = []
    if not font_dir.is_dir():
        return [f"Font directory not found: {font_dir}"]

    for font_name in FONT_FILES:
        font_path = font_dir / font_name
        if not font_path.is_file():
            errors.append(f"Missing font file: {font_path}")
            continue

        font_bytes = font_path.read_bytes()
        blob = hb.Blob(font_bytes)
        face = hb.Face(blob)

        with TTFont(font_path) as tt:
            glyph_order = tt.getGlyphOrder()
            cmap = tt.getBestCmap() or {}
            check_fvar_axes(tt, font_name, errors)

        for variations in AXES_CASES:
            hb_font = hb.Font(face)
            hb_font.set_variations(variations)
            axis_label = f"wght={variations['wght']}/opsz={variations['opsz']}"
            ctx = f"{font_name} ({axis_label})"
            before = len(errors)

            check_frac(hb_font, glyph_order, cmap, ctx, errors)
            check_f_liga(hb_font, glyph_order, cmap, ctx, errors)
            check_e_ss02(hb_font, glyph_order, cmap, ctx, errors)
            check_figures(hb_font, glyph_order, ctx, errors)

            status = "PASS" if len(errors) == before else "FAIL"
            print(f"[{status}] {ctx}")

    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"Usage: {argv[0]} <font_dir>", file=sys.stderr)
        return 2

    errors = run_regression(Path(argv[1]))
    if errors:
        print(f"\nRegression failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("\nAll nijiehon Serif 0.402 regression checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
