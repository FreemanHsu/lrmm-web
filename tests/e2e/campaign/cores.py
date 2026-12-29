"""Keep room for quest and recipe cores using the town's storage counter."""
from tests.e2e.pets import browser as pets


def deposits(roster,space):
    pocket=[p for p in roster if p['place']=='pocket']
    needed=max(0,len(pocket)+space-20)
    # Store only spare petrified drops from 025, never live pets or either
    # owl ingredient. Vault index 17 is reserved for the advanced product.
    spare=[p['id'] for p in pocket if p['kind']=='101' and p['state']=='石化']
    used={int(p['slot']) for p in roster if p['place']=='vault'}
    slots=[i for i in range(80) if i!=17 and i not in used]
    assert needed<=min(len(spare),len(slots)),('core space',needed,len(spare),len(slots))
    return list(zip(spare[:needed],slots[:needed]))


def reserve(g,space):
    a=g.a
    before=pets.roster(a)
    moves=deposits(before,space)
    for uid,slot in moves:
        pets.pet(a,uid,'vault',slot)
        saved=pets.byid(a,uid)
        assert saved['place']=='vault' and int(saved['slot'])==slot and saved['state']=='石化'
    after=pets.roster(a)
    assert {p['id'] for p in after}=={p['id'] for p in before}
    free=20-sum(p['place']=='pocket' for p in after)
    assert free>=space
    g.mark('core spaces reserved',deposited=len(moves),free=free)
