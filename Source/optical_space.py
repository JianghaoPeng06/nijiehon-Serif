"""Optical-size spacing adjustment for nijiehon Serif RC2 variable fonts.

Adds a gvar right-side phantom point delta to ``space`` (U+0020) and
``uni00A0`` (U+00A0) so their advance width varies linearly along ``opsz``
from 1170 (at default opsz=16) to 1050 (at opsz=48), independent of ``wght``.
"""

from __future__ import annotations

import math
from typing import Mapping

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation

EXPECTED_UPM = 6000
EXPECTED_AXES: Mapping[str, tuple[float, float, float]] = {
    "wght": (300.0, 300.0, 800.0),
    "opsz": (16.0, 16.0, 48.0),
}
TARGET_CODEPOINTS: Mapping[int, str] = {
    0x0020: "space",
    0x00A0: "uni00A0",
}
DEFAULT_WIDTH = 1170
DEFAULT_LSB = 0
MAX_OPSZ_WIDTH = 1050
WIDTH_DELTA = MAX_OPSZ_WIDTH - DEFAULT_WIDTH  # -120

_AXIS_TOLERANCE = 1e-6
_REQUIRED_TABLES = ("head", "fvar", "glyf", "gvar", "hmtx", "cmap")


def _is_close_triple(
    actual: tuple[float, float, float],
    expected: tuple[float, float, float],
) -> bool:
    return all(
        math.isclose(a, e, rel_tol=0.0, abs_tol=_AXIS_TOLERANCE)
        for a, e in zip(actual, expected)
    )


def _validate_preconditions(font: TTFont) -> None:
    if not isinstance(font, TTFont):
        raise TypeError(f"Expected fontTools.ttLib.TTFont, got {type(font).__name__}")

    missing_tables = [tag for tag in _REQUIRED_TABLES if tag not in font]
    if missing_tables:
        raise ValueError(f"Missing required OpenType table(s): {', '.join(missing_tables)}")

    if "HVAR" in font:
        raise ValueError(
            "Unexpected HVAR table present; gvar phantom point deltas would be ignored."
        )

    upm = font["head"].unitsPerEm
    if upm != EXPECTED_UPM:
        raise ValueError(f"Expected unitsPerEm={EXPECTED_UPM}, got {upm}")

    fvar_axes = font["fvar"].axes
    axes_by_tag = {axis.axisTag: axis for axis in fvar_axes}
    if len(axes_by_tag) != len(fvar_axes):
        raise ValueError("Duplicate axis tags found in fvar table.")

    if set(axes_by_tag.keys()) != set(EXPECTED_AXES.keys()):
        raise ValueError(
            f"Expected fvar axes {sorted(EXPECTED_AXES)}, got {sorted(axes_by_tag)}"
        )

    for tag, expected_range in EXPECTED_AXES.items():
        axis = axes_by_tag[tag]
        actual_range = (
            float(axis.minValue),
            float(axis.defaultValue),
            float(axis.maxValue),
        )
        if not _is_close_triple(actual_range, expected_range):
            raise ValueError(
                f"Axis '{tag}' range mismatch: expected {expected_range}, got {actual_range}"
            )

    best_cmap = font.getBestCmap()
    if best_cmap is None:
        raise ValueError("Font does not contain a usable Unicode cmap subtable.")

    unicode_subtables = [
        subtable
        for subtable in font["cmap"].tables
        if subtable.isUnicode() and subtable.format != 14
    ]

    glyf = font["glyf"]
    hmtx = font["hmtx"]
    gvar = font["gvar"]

    for codepoint, glyph_name in TARGET_CODEPOINTS.items():
        mapped_name = best_cmap.get(codepoint)
        if mapped_name != glyph_name:
            raise ValueError(
                f"cmap U+{codepoint:04X} mismatch: expected '{glyph_name}', got {mapped_name!r}"
            )

        for subtable in unicode_subtables:
            if codepoint in subtable.cmap and subtable.cmap[codepoint] != glyph_name:
                raise ValueError(
                    f"cmap subtable (platform={subtable.platformID}, "
                    f"platEnc={subtable.platEncID}, format={subtable.format}) "
                    f"maps U+{codepoint:04X} to {subtable.cmap[codepoint]!r}, "
                    f"expected '{glyph_name}'"
                )

        if glyph_name not in glyf:
            raise ValueError(f"Glyph '{glyph_name}' not found in glyf table.")

        glyph = glyf[glyph_name]
        is_var_composite = getattr(glyph, "isVarComposite", lambda: False)()
        coords = getattr(glyph, "coordinates", None)
        components = getattr(glyph, "components", None)
        if (
            glyph.isComposite()
            or is_var_composite
            or glyph.numberOfContours != 0
            or coords
            or components
        ):
            raise ValueError(
                f"Glyph '{glyph_name}' must be an empty outline glyph "
                f"(numberOfContours={glyph.numberOfContours})."
            )

        if glyph_name not in hmtx.metrics:
            raise ValueError(f"Glyph '{glyph_name}' not found in hmtx table.")

        actual_metrics = hmtx[glyph_name]
        if actual_metrics != (DEFAULT_WIDTH, DEFAULT_LSB):
            raise ValueError(
                f"hmtx mismatch for '{glyph_name}': "
                f"expected ({DEFAULT_WIDTH}, {DEFAULT_LSB}), got {actual_metrics}"
            )

        existing_variations = gvar.variations.get(glyph_name)
        if existing_variations:
            raise ValueError(
                f"Glyph '{glyph_name}' already has {len(existing_variations)} gvar tuple(s)."
            )


def apply_spacing(font: TTFont) -> TTFont:
    """Apply optical-size advance width variation to space and uni00A0 in place.

    Keeps the default hmtx advance width (1170, lsb=0) at opsz=16 and adds a
    single gvar TupleVariation on opsz=(0.0, 1.0, 1.0) shifting the right-side
    phantom point (index 1 of the 4 phantom points on an empty glyph) by -120
    so the width linearly reaches 1050 at opsz=48 across all wght values.
    """
    _validate_preconditions(font)

    gvar = font["gvar"]
    # For an empty glyf glyph (0 contour points), gvar coordinates hold only
    # the 4 TrueType phantom points: [left, right, top, bottom].
    for glyph_name in TARGET_CODEPOINTS.values():
        gvar.variations[glyph_name] = [
            TupleVariation(
                {"opsz": (0.0, 1.0, 1.0)},
                [(0, 0), (WIDTH_DELTA, 0), (0, 0), (0, 0)],
            )
        ]

    return font
