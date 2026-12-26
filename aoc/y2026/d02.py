from itertools import pairwise, product

COLORS = "roygbv"
START = "r"
STEPS = {
    (a, b): (COLORS.index(b) - COLORS.index(a)) % 6 or 6
    for a, b in product(COLORS, repeat=2)
}
FURTHEST_FIRST = START + COLORS[:0:-1]  # rvbgyo


def part1(data: str) -> int:
    return sum(STEPS[pair] for pair in pairwise(START + data.strip()))


def part2(data: str) -> int:
    return part1("".join(c * data.count(c) for c in FURTHEST_FIRST))


assert part1("roygbv") == 11
assert part1("vbgyor") == 30
assert part1("vvvvvv") == 35

assert part2("vrvbvg") == 33
assert part2("groovyyoyo") == 55
assert part2("roygbvroygbvroygbv") == 103
