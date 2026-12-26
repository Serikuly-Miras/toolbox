from collections import Counter
from math import prod


def by_frequency(data: str) -> list[int]:
    return [n for n, _ in Counter(map(int, data.split())).most_common()]


def part1(data: str) -> int:
    return prod(by_frequency(data)[:3])


def part2(data: str) -> int:
    return prod(by_frequency(data)[-3:])


assert (
    part1("57 57 55 57 76 78 57 45 43 78 43 76 43 78 57 45 57 76 43 43 76")
    == 76 * 57 * 43
)
