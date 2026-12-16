"""Write a short rescue plan for an oversalted pot of vegetable soup."""

import os

PLAN = (
    "1. Ladle out one-third of the broth (about 750 ml from a 2.25 L pot) "
    "into a jar; freeze it for the next soup.\n"
    "2. Top up with 750 ml hot water (never stock), plus 200 g frozen peas "
    "or finely diced potato and 1 tsp sugar; simmer 10 minutes.\n"
    "3. Taste at minute 12. Still sharp? Repeat with 250 ml swaps, then "
    "finish with 2 tsp lemon juice and 15 g butter; serve by minute 20.\n"
    "Why it works: only dilution truly lowers salt; swapping broth for "
    "water cuts it by a third without wasting food, while acid and fat "
    "soften what remains."
)


def main() -> None:
    words = PLAN.split()
    assert len(words) <= 120, len(words)
    assert len(PLAN) <= 780, len(PLAN)
    assert "Why it works:" in PLAN
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.txt"
    except OSError:
        target = "entry.txt"
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(PLAN + "\n")
    print(PLAN)
    print(f"[{len(words)} words, {len(PLAN)} chars]")


if __name__ == "__main__":
    main()
