"""Write a one-formula spreadsheet guide: clean a messy list in place."""

import os

GUIDE = """Clean a messy mailing list in one cell (Google Sheets)
Formula, paste it in B2:
=SORT(UNIQUE(TOCOL(MAP(A2:A500,LAMBDA(x,IF(TRIM(x)="",NA(),TRIM(x)))),2)))
Example: column A holds ana@x.com, " ana@x.com " (stray spaces), bob@x.com, a blank row, cy@x.com, bob@x.com. The formula spills exactly:
ana@x.com
bob@x.com
cy@x.com
When to use it: any sign-up or customer list pasted from forms and emails, where deleting blanks, duplicates and stray spaces by hand eats an hour. Widen A2:A500 to your last row; one cell cleans 50 rows or 5,000.
Error checklist:
- #REF! means something already sits in the spill area below B2; clear it.
- A name appears twice: check for a hidden character TRIM cannot remove, such as a non-breaking space; retype that row.
- Numbers stored as text stay text, so 007 and 7 count as different entries.
- Empty result: the range points at the wrong column, or every cell is blank.
- Do not paste values over column A afterwards, or the list stops updating itself."""


def main() -> None:
    assert len(GUIDE) <= 1000, len(GUIDE)
    assert GUIDE.count("=SORT(UNIQUE(TOCOL(") == 1
    for part in ("Example:", "When to use it:", "Error checklist:"):
        assert part in GUIDE, part
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.txt"
    except OSError:
        target = "entry.txt"
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(GUIDE + "\n")
    print(GUIDE)
    print(f"[{len(GUIDE)} chars]")


if __name__ == "__main__":
    main()
