import sys
from importlib import import_module
from pathlib import Path

INPUTS = Path(__file__).parent / "inputs"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: uv run run.py YEAR DAY")
    year, day = map(int, sys.argv[1:])

    solution = import_module(f"y{year}.d{day:02}")
    data = (INPUTS / str(year) / f"{day:02}.txt").read_text()

    for name in ("part1", "part2"):
        if part := getattr(solution, name, None):
            print(f"{name}: {part(data)}")


if __name__ == "__main__":
    main()
