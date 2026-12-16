"""Write a 30 g inspired-by citrus-woody perfume recipe."""

import os

OILS = {
    "lemon": 0.9,
    "grapefruit": 1.2,
    "mint": 0.2,
    "ginger": 0.5,
    "cedarwood": 1.5,
    "sandalwood": 1.2,
    "incense": 0.5,
}
ALCOHOL_G = 24.0

RECIPE = """Citrus-Woody Kitchen Perfume (30 g, original inspired-by blend)
Weigh into a glass bottle: lemon 0.9 g, grapefruit 1.2 g, mint 0.2 g, ginger 0.5 g, cedarwood 1.5 g, sandalwood 1.2 g, incense 0.5 g (6.0 g oils). Add 24.0 g perfumer's alcohol: 30.0 g total, 20% fragrance.
1. Add cedarwood, sandalwood and incense first, then ginger, mint, lemon and grapefruit; swirl 30 seconds.
2. Pour in the alcohol away from any flame, cap tightly, shake gently for 1 minute, and label with the date.
3. Macerate 14 days in a dark cupboard, shaking once daily; rest 2 more days, then decant into a spray bottle, leaving any sediment behind. The bright citrus settles over the dry cedar-incense base.
Patch test: dab a little on the inner elbow, wait 24 hours, and do not wear it if redness or itching appears."""


def main() -> None:
    oil_total = round(sum(OILS.values()), 10)
    assert oil_total == 6.0, oil_total
    assert oil_total + ALCOHOL_G == 30.0
    assert len(RECIPE) <= 800, len(RECIPE)
    for note in OILS:
        assert note in RECIPE, note
    assert RECIPE.rstrip().startswith("Citrus-Woody")
    assert "Patch test:" in RECIPE.splitlines()[-1]
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.txt"
    except OSError:
        target = "entry.txt"
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(RECIPE + "\n")
    print(RECIPE)
    print(f"[{len(RECIPE)} chars, oils {oil_total} g]")


if __name__ == "__main__":
    main()
