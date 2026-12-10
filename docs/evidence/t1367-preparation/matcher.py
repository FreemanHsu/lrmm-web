"""Fixed807 current configuration matcher. Pure; never executes a query."""
FIELDS = ('idx', 'type', 'price', 'maxCnt', 'require_level', 'require_type', 'require_value', 'equip_type', 'equip_part0', 'equip_part1', 'equip_part2', 'block_part0', 'block_part1', 'duration', 'duration_type', 'restrict_type', 'make_synergy_type', 'make_synergy_level', 'roll_spell_idx', 'roll_spell_level', 'rarity', 'barter_price', 'item_count', 'effect_count', 'effect_type', 'effect_sub_type', 'effect_value')
EXPECTED = (807, 2, 200, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 5, 200, 23017)
QUERY = 'SELECT COALESCE(i.idx,-1),COALESCE(i.type,-1),COALESCE(i.price,-1),COALESCE(i.maxCnt,-1),COALESCE(i.require_level,-1),COALESCE(i.require_type,-1),COALESCE(i.require_value,-1),COALESCE(i.equip_type,-1),COALESCE(i.equip_part0,-1),COALESCE(i.equip_part1,-1),COALESCE(i.equip_part2,-1),COALESCE(i.block_part0,-1),COALESCE(i.block_part1,-1),COALESCE(i.duration,-1),COALESCE(i.duration_type,-1),COALESCE(i.restrict_type,-1),COALESCE(i.make_synergy_type,-1),COALESCE(i.make_synergy_level,-1),COALESCE(i.roll_spell_idx,-1),COALESCE(i.roll_spell_level,-1),COALESCE(i.rarity,-1),COALESCE(i.barter_price,-1),(SELECT COUNT(*) FROM S_Data.s_item ic WHERE ic.idx=807),(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData ec WHERE ec.item_idx=807),COALESCE(e.effective_type,-1),COALESCE(e.effective_sub_type,-1),COALESCE(e.effective_value,-1) FROM S_Data.s_item i LEFT JOIN S_Data.s_ItemEffectiveData e ON e.item_idx=i.idx WHERE i.idx=807 LIMIT 2;'
ALLOWED_QUERIES = (QUERY,)

def expected_rows():
    return [list(EXPECTED)]

def classify_rows(rows):
    return (type(rows) is list and len(rows)==1 and type(rows[0]) is list
            and len(rows[0])==27 and all(type(v) is int for v in rows[0])
            and tuple(rows[0])==EXPECTED)
