"""Write an original mahogany-teakwood inspired candle recipe."""

import os

WAX_G = 200.0
NOTES_G = {
    "mahogany": 8.0,
    "black teakwood": 6.0,
    "dark oak": 4.0,
    "frosted lavender": 2.0,
}

RECIPE = """Mahogany Woods Candle (original inspired-by blend, one 80 mm jar)
You need: 200 g soy wax flakes, 20 g fragrance oils total, and one CD-18 cotton wick (about 2 g). Blend the fragrance from the public notes: mahogany 8 g, black teakwood 6 g, dark oak 4 g, frosted lavender 2 g. Wax plus fragrance makes 220 g of pourable candle (10 g fragrance per 100 g wax).
1. Stick the wick to the jar centre and hold it straight with a peg.
2. Melt the wax in a jug standing in hot water until it reaches 70 C; never heat it over a direct flame.
3. Cool to 60 C, stir in the fragrance blend for 2 full minutes.
4. At 50-55 C pour slowly into the jar, tap out bubbles, and leave undisturbed 24 hours. Trim the wick to 5 mm.
Cure 10 days before first burn so deep woods settle under the cool lavender; then let the melt pool reach the edges (about 2 hours) to prevent tunnelling.
Burn safety: burn on a heatproof surface, never leave it unattended, and stop when 10 mm of wax remains."""


def main() -> None:
    fragrance = sum(NOTES_G.values())
    assert fragrance == 20.0
    assert WAX_G + fragrance == 220.0
    assert len(RECIPE) <= 1000, len(RECIPE)
    for note in NOTES_G:
        assert note in RECIPE, note
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.txt"
    except OSError:
        target = "entry.txt"
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(RECIPE + "\n")
    print(RECIPE)
    print(f"[{len(RECIPE)} chars]")


if __name__ == "__main__":
    main()
