"""S19. Two new players, real 057 counters, no seeded wallet, pet, quest or loot."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests.e2e.items.controls import begin, cash, count, event, player, state, world
from tests.e2e.town import checks, conversations, expedition, recovery, scene


def run(browser):
    sites = begin('s19')
    expedition.sources(sites)
    event('added service targets', count=len(scene.people()))
    a, b = pages = [player(browser, i, rabbit=False) for i in range(2)]
    assert state(a)['player']['id'] != state(b)['player']['id']
    conversations.town_shopping(a, b)
    seen = set()
    expedition.pets(a, sites, seen)
    expedition.shards(b, sites, seen)
    for p in pages:
        w = state(p)
        assert w['game']['home'] == checks.DEFAULT and w['map'] == '057'
        assert count(w, 8593, True) == 98 and count(w, 431, True) == 1
        assert count(w, 3316, True) == 1 and count(w, 8115, True) == 10
    assert cash(state(a))[1] == 670
    recovery.restart(pages, 'pair')


if __name__ == '__main__':
    world.main(run)
