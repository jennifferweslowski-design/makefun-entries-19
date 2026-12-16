"""Write one 3 A.M. text from a cat, in a single line."""

import os

TEXT = (
    "wake up. i knocked your water off the nightstand, now i'm thirsty, "
    "and the hallway is haunted. snacks, not questions"
)


def main() -> None:
    assert "\n" not in TEXT
    assert 0 < len(TEXT) <= 120, len(TEXT)
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.txt"
    except OSError:
        target = "entry.txt"
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(TEXT + "\n")
    print(TEXT)
    print(f"[{len(TEXT)} chars]")


if __name__ == "__main__":
    main()
