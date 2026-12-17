"""Exact waiting-time distribution for the proposed personal material guarantee."""
from collections import defaultdict
from fractions import Fraction


def distribution(p, limit=5):
    # On the last attempt a normal hit and a forced hit give exactly one drop.
    law = {0: Fraction(1)}
    for total in range(1, 16):
        next_law = defaultdict(Fraction)
        for prior, weight in law.items():
            for k in range(1, limit + 1):
                next_law[prior+k] += weight * (1-p)**(k-1) * (p if k < limit else 1)
        law = next_law
        if sum(law.values()) != 1:
            raise ValueError('invalid probability mass')
        if total in (3, 5, 7, 8, 15):
            mean = sum(k * v for k, v in law.items())
            ranks = []
            mass = 0
            for k in sorted(law):
                mass += law[k]
                while len(ranks) < 3 and mass * 100 >= (50, 95, 99)[len(ranks)]:
                    ranks.append(k)
            yield total, float(mean), ranks, max(k for k in law if law[k] > 0)


if __name__ == '__main__':
    for scale in (100, 25):
        p = Fraction(45 * scale, 10000)
        print('DropPercent', scale, 'individual chance', p)
        for count, expected, ranks, worst in distribution(p):
            print(f'{count:2} crystals  mean={expected:.3f}  p50/p95/p99={ranks}  max={worst}')
