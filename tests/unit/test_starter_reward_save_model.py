"""T247 synthetic SQL rows only; no actual choice2 or database samples."""
import _paths
import copy
import ast
import re
import unittest

import starter_reward_save_model as model
import test_starter_reward_snapshot as snapshots


def fixture():
    public = snapshots.destination()
    tables = [dict(ordinal=1, name=t) for t in model.TABLES]
    metadata = {}
    for table in model.TABLES:
        columns = model.COLUMNS[table] + (('name',) if table == 'u_hero' else ())
        metadata[table] = [dict(ordinal=i + 1,
            name=f'{table}__{column}__' + ('varchar' if column == 'name' else 'bigint') + '__1__0')
            for i, column in enumerate(columns)]
    hero = dict(id_idx=1, hero_order=1, serial=model.SERIAL, hero_type=0, nickname=1,
                now_zone_idx=57, now_zone_x=90, now_zone_y=110, revive_zone_idx=57,
                gold=0, skill_point=0)
    records = {t: [] for t in model.TABLES}
    records['u_hero'] = [hero]
    for i, value in enumerate(public['world']['inventory']['pocket'].values()):
        records['u_item'].append(dict(id_idx=1, hero_order=1, serial=2**63 + i + 1,
            item_idx=value['item'], socket_type=0, socket_num=value['slot'], count=value['count'],
            opt=value['option'], opt_level=value['option_level'], duration=value['duration'],
            synergy=value['synergy'], synergy_level=value['synergy_level']))
    for i, pet in enumerate(public['world']['pets'].values()):
        raw = bytes.fromhex(pet['origin']['record_hex'])
        record = dict.fromkeys(model.PET_COLUMNS, 0)
        record.update(id_idx=1, hero_order=1, serial=2**63 + i + 100,
            position=pet['storage'], hench_order=pet['slot'], monster_type=pet['resource'],
            sex=pet['sex'], state=pet['variant'], mixnum=int.from_bytes(raw[31:33], 'little'),
            baselevel=pet['level'], exp=int.from_bytes(raw[37:45], 'little'),
            hp=pet['stats'][10], mp=pet['stats'][11], growthtype=raw[90],
            enchant_grade=raw[91], item_slot_total=pet['equipment_slots'])
        for j in range(3):
            record[f'item_idx_{j}'] = pet['equipment_items'][j]
            record[f'item_duration_{j}'] = pet['equipment_durations'][j]
        records['u_hench_1'].append(record)
    rows = {t: [[model.MARKERS[t]] + ([1] if t == 'u_hero' else [])
                + [r[c] for c in model.COLUMNS[t]] for r in records[t]] for t in model.TABLES}
    counts = [[2480 + i, len(rows[t])] for i, t in enumerate(model.TABLES)]
    return public, dict(table_rows=tables, metadata=metadata, rows=rows,
                        counts_before=counts, counts_after=copy.deepcopy(counts))


def grouped_metadata(data):
    return [dict(ordinal=row['ordinal'], name=model.METADATA_TAGS[table] + '__' + row['name'])
            for table in model.TABLES for row in data['metadata'][table]]


def set_field(data, table, field, value, index=0):
    offset = 2 if table == 'u_hero' else 1
    data['rows'][table][index][model.COLUMNS[table].index(field) + offset] = value


class StarterRewardSaveModelTests(unittest.TestCase):
    def test_grouped_sql_exact_predicates_tags_and_total_row_bound(self):
        # Independent columns protect against accidental changes shared by the
        # SQL generator and model constants. One SELECT, including all 65 fields.
        columns = {
            'u_hero': 'id_idx,hero_order,serial,hero_type,nickname,now_zone_idx,now_zone_x,now_zone_y,revive_zone_idx,gold,skill_point,name',
            'u_item': 'id_idx,hero_order,serial,item_idx,socket_type,socket_num,count,opt,opt_level,duration,synergy,synergy_level',
            'u_hench_1': 'id_idx,hero_order,serial,position,hench_order,monster_type,sex,state,mixnum,baselevel,max_baselevel,exp,str,dex,aim,luck,hp,mp,growthtype,race_val,enchant_grade,item_slot_total,item_idx_0,item_serial_0,item_duration_0,item_idx_1,item_serial_1,item_duration_1,item_idx_2,item_serial_2,item_duration_2,duration',
            'u_hero_quest': 'id_idx,hero_order,switch_number,success_count',
            'u_HeroSkill': 'heroIndex,heroSocketNum,skillIndex,skillLevel,skillPoint',
        }
        expected = "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',CASE BINARY TABLE_NAME "
        expected += ' '.join(f"WHEN '{t}' THEN '{2620+i}'" for i,t in enumerate(columns))
        expected += " END,'__',TABLE_NAME,'__',COLUMN_NAME,'__',DATA_TYPE,'__',(COLUMN_TYPE LIKE '%unsigned%'),'__',(IS_NULLABLE='YES')) FROM information_schema.COLUMNS WHERE "
        expected += ' OR '.join("(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='" + t
            + "' AND BINARY COLUMN_NAME IN (" + ','.join("'" + c + "'" for c in names.split(',')) + '))'
            for t,names in columns.items())
        expected += ' ORDER BY BINARY TABLE_NAME,ORDINAL_POSITION LIMIT 66;'
        self.assertEqual(model.METADATA_ROW_COUNT,65)
        self.assertEqual(model.METADATA_GROUP_QUERY,expected)
        self.assertEqual(expected.count('SELECT '),1)
        self.assertEqual(expected.count(';'),1)
        for table,sql in model.METADATA_QUERIES.items():
            predicate=sql.split(' WHERE ',1)[1].split(' ORDER BY ',1)[0]
            self.assertIn('('+predicate+')',expected)

    def test_grouped_metadata_preserves_legacy_format_and_checks_all_rows(self):
        _,data=fixture()
        rows=grouped_metadata(data)
        self.assertEqual(model.split_metadata_group(rows),data['metadata'])
        reversed_groups=model.split_metadata_group(list(reversed(rows)))
        self.assertEqual(model.validate_metadata(reversed_groups),model.validate_metadata(data['metadata']))
        mutations = {
            'missing': lambda r:r.pop(),
            'extra': lambda r:r.append(dict(r[0])),
            'duplicate': lambda r:r.__setitem__(-1,dict(r[-2])),
            'missing_table': lambda r:r.__setitem__(slice(-5,None),copy.deepcopy(r[:5])),
            'cross_table': lambda r:r[0].update(name=r[0]['name'].replace('2620__','2621__')),
            'unknown_tag': lambda r:r[0].update(name=r[0]['name'].replace('2620','9999')),
            'tag_case': lambda r:r[0].update(name=r[0]['name'].replace('u_hero','U_HERO')),
            'column_case': lambda r:r[0].update(name=r[0]['name'].replace('id_idx','ID_IDX')),
            'unknown_column': lambda r:r[0].update(name=r[0]['name'].replace('id_idx','other')),
            'type_case': lambda r:r[0].update(name=r[0]['name'].replace('bigint','BIGINT')),
            'unsupported_type': lambda r:r[0].update(name=r[0]['name'].replace('bigint','decimal')),
            'unsigned': lambda r:r[0].update(name=r[0]['name'].replace('__1__0','__2__0')),
            'null_bit': lambda r:r[0].update(name=r[0]['name'].replace('__1__0','__1__NULL')),
            'missing_bit': lambda r:r[0].update(name=r[0]['name'].rsplit('__',1)[0]),
            'extra_bit': lambda r:r[0].update(name=r[0]['name']+'__0'),
            'duplicate_ordinal': lambda r:r[1].update(ordinal=1),
            'bool_ordinal': lambda r:r[0].update(ordinal=True),
            'float_ordinal': lambda r:r[0].update(ordinal=1.0),
            'str_ordinal': lambda r:r[0].update(ordinal='1'),
            'null_ordinal': lambda r:r[0].update(ordinal=None),
            'zero_ordinal': lambda r:r[0].update(ordinal=0),
            'large_ordinal': lambda r:r[0].update(ordinal=4097),
            'null_name': lambda r:r[0].update(name=None),
            'extra_key': lambda r:r[0].update(extra=1),
            'missing_key': lambda r:r[0].pop('ordinal'),
            'wrong_row': lambda r:r.__setitem__(0,[]),
        }
        for name,mutate in mutations.items():
            changed=copy.deepcopy(rows);mutate(changed)
            with self.subTest(name=name),self.assertRaises(ValueError):
                model.split_metadata_group(changed)
        for wrong in (None,{},tuple(rows),True):
            with self.subTest(wrong_type=type(wrong)),self.assertRaises(ValueError):
                model.split_metadata_group(wrong)

    def test_remote_parser_actual_expression_preserves_grouped_model_input(self):
        import check_starter_reward_save as driver
        _,data=fixture()
        rows=grouped_metadata(data)
        # Extract only the actual parser expression; never execute REMOTE I/O.
        tree=ast.parse(driver.REMOTE)
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign)
                  and any(isinstance(t,ast.Name) and t.id=='columns' for t in n.targets))
        parser=compile(ast.Expression(node.value),'<synthetic-parser>','eval')
        output='\r\n'.join(str(r['ordinal'])+'\tNPC_COL_'+r['name'] for r in reversed(rows))
        parsed=eval(parser,{'re':re,'output':output})
        self.assertEqual(model.validate_metadata(model.split_metadata_group(parsed)),
                         model.validate_metadata(data['metadata']))
        for corrupted in (output+'\r\n1\tNPC_COL_'+rows[0]['name'],
                          output.replace('1\tNPC_COL_2620__u_hero__id_idx','NULL\tNPC_COL_2620__u_hero__id_idx')):
            with self.assertRaises(ValueError):
                model.split_metadata_group(eval(parser,{'re':re,'output':corrupted}))

    def test_synthetic_match_keeps_unresolved_axes_and_real_numeric_evidence(self):
        public, data = fixture()
        original = copy.deepcopy((public, data))
        result = model.compare_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertEqual(result['reward_target_evaluation'], 'external_T233_manifest_comparison')
        self.assertEqual(len(result['pet_observations']), 6)
        self.assertEqual(result['stored']['u_hero'][0]['serial'], str(model.SERIAL))
        self.assertEqual(result['stored']['u_item'][0]['serial'], str(2**63 + 1))
        self.assertTrue(result['unknown'])
        result['stored']['u_item'][0]['count'] = 333
        result['pet_observations'][0]['base_stats']['str'] = 444
        self.assertEqual((public, data), original)

    def test_every_comparable_hero_item_pet_field_detects_difference(self):
        groups = {'u_hero': ('nickname', 'now_zone_idx', 'now_zone_x', 'now_zone_y',
                             'revive_zone_idx', 'gold', 'skill_point'),
                  'u_item': ('item_idx', 'count', 'opt', 'opt_level', 'synergy', 'synergy_level'),
                  'u_hench_1': ('monster_type', 'sex', 'state', 'mixnum', 'baselevel',
                               'exp', 'hp', 'mp', 'growthtype', 'enchant_grade', 'item_slot_total',
                               'item_idx_0', 'item_idx_1', 'item_idx_2')}
        for table, fields in groups.items():
            for field in fields:
                with self.subTest(table=table, field=field):
                    public, data = fixture()
                    offset = (2 if table == 'u_hero' else 1) + model.COLUMNS[table].index(field)
                    data['rows'][table][0][offset] += 1
                    self.assertEqual(model.compare_save(public, **data)['state'], 'mismatch')

    def test_no_twelve_slot_assumption_and_addresses_are_compared(self):
        public, data = fixture()
        # Synthetic legal-width alternative stacking, not a claim about server configuration.
        pocket = public['world']['inventory']['pocket']
        duplicate = next((a, b) for a in pocket for b in pocket if int(a) < int(b)
                         and pocket[a]['item'] == pocket[b]['item'])
        a, b = duplicate
        pocket[a]['count'] += pocket[b]['count']
        del pocket[b]
        rows = data['rows']['u_item']
        at = model.ITEM_COLUMNS.index('socket_num') + 1
        next(r for r in rows if r[at] == int(a))[model.ITEM_COLUMNS.index('count') + 1] = 2
        rows[:] = [r for r in rows if r[at] != int(b)]
        data['counts_before'][1][1] -= 1
        data['counts_after'][1][1] -= 1
        self.assertEqual(model.compare_save(public, **data)['state'], 'compared_fields_match')
        set_field(data, 'u_item', 'socket_num', 79)
        self.assertEqual(model.compare_save(public, **data)['state'], 'mismatch')

    def test_duration_changes_are_preserved_not_invented_expiry_or_silent_full_save(self):
        public, data = fixture()
        set_field(data, 'u_item', 'duration', 999)
        set_field(data, 'u_hench_1', 'duration', 123)
        set_field(data, 'u_hench_1', 'item_duration_0', 321)
        result = model.compare_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['duration_observations'][0]['stored_raw'], 999)
        self.assertFalse(result['duration_observations'][0]['raw_equal'])
        self.assertIn('duration_units_and_elapsed_time', result['unknown'])
        self.assertNotEqual(result['persistence'], 'verified')

    def test_untouched_8326_requires_exact_seconds_in_public_and_saved_rows(self):
        public,data=fixture()
        item=next(v for v in public['world']['inventory']['pocket'].values() if v['item']==8326)
        at=next(i for i,r in enumerate(data['rows']['u_item']) if r[1+model.ITEM_COLUMNS.index('item_idx')]==8326)
        item['duration']=10800
        set_field(data,'u_item','duration',10800,at)
        result=model.compare_save(public,**data,untouched_starter_reward=True)
        self.assertEqual(result['state'],'compared_fields_match')
        self.assertEqual(result['item_duration_rule']['units'],'config_minutes_to_internal_and_wire_and_sql_seconds')
        self.assertIn('other_item_and_pet_duration_units_and_elapsed_time',result['unknown'])
        for side in ('public','sql','both'):
            p,d=copy.deepcopy(public),copy.deepcopy(data)
            if side in ('public','both'):next(v for v in p['world']['inventory']['pocket'].values() if v['item']==8326)['duration']=10740
            if side in ('sql','both'):set_field(d,'u_item','duration',10740,at)
            with self.subTest(side=side):
                checked=model.compare_save(p,**d,untouched_starter_reward=True)
                self.assertEqual(checked['state'],'mismatch')
                self.assertNotEqual(checked['persistence'],'verified')
        # The explicit evidence flag is never inferred from an empty equip map.
        self.assertEqual(model.compare_save(public,**data)['item_duration_rule'],None)

    def test_saved_base_stats_do_not_alias_packet_display_stats(self):
        public, data = fixture()
        for field in ('str', 'dex', 'aim', 'luck', 'race_val', 'max_baselevel'):
            set_field(data, 'u_hench_1', field, 17)
        result = model.compare_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['pet_observations'][0]['base_stats']['str'], 17)

    def test_incomplete_and_stale_proofs_do_not_report_match_or_missing_reward(self):
        for key in ('entry66', 'inventory68', 'pets', 'skills', 'quests43', 'gold', 'owner'):
            public, data = fixture()
            public['barriers'][key]['epoch'] -= 1
            result = model.compare_save(public, **data)
            self.assertEqual(result['state'], 'incomplete')
            self.assertEqual(result['differences'], [])

    def test_wrong_owner_name_serial_and_public_identity_refused(self):
        for table in model.TABLES[:3]:
            for field, value in (('id_idx', 2), ('hero_order', 0)):
                public, data = fixture()
                set_field(data, table, field, value)
                with self.assertRaises(ValueError):
                    model.compare_save(public, **data)
        for field, value in (('serial', model.SERIAL + 1), ('hero_type', 1)):
            public, data = fixture()
            set_field(data, 'u_hero', field, value)
            with self.assertRaises(ValueError):
                model.compare_save(public, **data)
        public, data = fixture()
        data['rows']['u_hero'][0][1] = 0
        with self.assertRaises(ValueError):
            model.compare_save(public, **data)
        public, data = fixture()
        public['identity']['slot'] = 0
        with self.assertRaises(ValueError):
            model.compare_save(public, **data)

    def test_bool_float_string_negative_overflow_and_nullable_transport_refused(self):
        for value in (True, 1.0, '1', None, -1, 2**16):
            public, data = fixture()
            set_field(data, 'u_item', 'count', value)
            with self.assertRaises(ValueError):
                model.compare_save(public, **data)
        public, data = fixture()
        data['rows']['u_item'].pop()  # Helper silently filtered a NULL-bearing row.
        with self.assertRaises(ValueError):
            model.compare_save(public, **data)

    def test_metadata_missing_duplicate_unknown_type_unsigned_and_ordinal(self):
        for mutation in ('missing', 'duplicate', 'type', 'unsigned', 'ordinal', 'extra', 'serial_type'):
            public, data = fixture()
            rows = data['metadata']['u_item']
            if mutation == 'missing': rows.pop()
            elif mutation == 'duplicate': rows[-1] = dict(rows[0])
            elif mutation == 'type': rows[0]['name'] = rows[0]['name'].replace('bigint', 'varchar')
            elif mutation == 'unsigned': rows[0]['name'] = rows[0]['name'].replace('__1__0', '__x__0')
            elif mutation == 'ordinal': rows[0]['ordinal'] = True
            elif mutation == 'extra': rows.append(dict(rows[0]))
            else: rows[2]['name'] = rows[2]['name'].replace('bigint', 'int')
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                model.compare_save(public, **data)

    def test_observed_signed_type_range_enforced(self):
        public, data = fixture()
        data['metadata']['u_item'][2]['name'] = 'u_item__serial__bigint__0__0'
        with self.assertRaises(ValueError):
            model.compare_save(public, **data)

    def test_table_case_base_type_counts_cardinality_and_duplicate_markers(self):
        for mutation in ('table', 'base', 'count_change', 'count_bool', 'count_duplicate', 'count_cap'):
            public, data = fixture()
            if mutation == 'table': data['table_rows'][-1]['name'] = 'u_heroskill'
            elif mutation == 'base': data['table_rows'][0]['ordinal'] = 0
            elif mutation == 'count_change': data['counts_after'][1][1] += 1
            elif mutation == 'count_bool': data['counts_before'][0][1] = True
            elif mutation == 'count_duplicate': data['counts_before'][-1][0] = 2480
            else: data['counts_before'][2][1] = data['counts_after'][2][1] = 24
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                model.compare_save(public, **data)

    def test_duplicate_slots_serials_zero_serial_invalid_positions(self):
        for table, field, value in (('u_item', 'socket_num', 0), ('u_hench_1', 'hench_order', 0),
                                    ('u_hench_1', 'serial', 0),
                                    ('u_item', 'socket_type', 1), ('u_hench_1', 'position', 2)):
            public, data = fixture()
            set_field(data, table, field, value, index=1)
            with self.assertRaises(ValueError):
                model.compare_save(public, **data)
        public, data = fixture()
        set_field(data, 'u_hench_1', 'serial', 2**63 + 100, index=1)
        with self.assertRaises(ValueError):
            model.compare_save(public, **data)

    def test_item_zero_and_repeated_stack_serials_are_observations(self):
        public, data = fixture()
        set_field(data, 'u_item', 'serial', 0)
        set_field(data, 'u_item', 'serial', 0, index=1)
        result = model.compare_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(sum(r['serial'] == '0' for r in result['stored']['u_item']), 2)

    def test_nonempty_quests_skills_not_discarded_or_interpreted(self):
        for table, payload, count_index in (('u_hero_quest', [1, 1, 161, 123], 3),
                                             ('u_HeroSkill', [1, 1, 1, 5, 10], 4)):
            public, data = fixture()
            data['rows'][table] = [[model.MARKERS[table]] + payload]
            data['counts_before'][count_index][1] = data['counts_after'][count_index][1] = 1
            result = model.compare_save(public, **data)
            self.assertEqual(result['state'], 'mismatch')
            self.assertEqual(len(result['stored'][table]), 1)

    def test_pet_raw_integrity_and_six_resources(self):
        public, data = fixture()
        public['world']['pets']['1:0']['origin']['raw_hash'] = '0' * 64
        with self.assertRaises(ValueError):
            model.compare_save(public, **data)
        public, data = fixture()
        data['rows']['u_hench_1'].pop()
        data['counts_before'][2][1] = data['counts_after'][2][1] = 5
        self.assertEqual(model.compare_save(public, **data)['state'], 'mismatch')

    def test_fixed_queries_are_select_only_no_filter_hides_extra_rows(self):
        queries = [model.TABLE_QUERY, model.COUNT_QUERY, model.METADATA_GROUP_QUERY, *model.METADATA_QUERIES.values(), *model.DATA_QUERIES.values()]
        for query in queries:
            self.assertTrue(query.startswith('SELECT '))
            self.assertEqual(query.count(';'), 1)
            self.assertTrue(query.endswith(';'))
            self.assertNotIn('SELECT *', query)
        for table, query in model.DATA_QUERIES.items():
            self.assertIn('=1 AND ', query)
            self.assertNotIn('position=', query)
            self.assertNotIn('socket_type=', query)
            self.assertIn(f'LIMIT {model.CAPACITIES[table]+1}', query)
        with self.assertRaises(TypeError):
            model.DATA_QUERIES['u_hero'] = 'SELECT 1;'

    def test_static_archive_exact_sql_names_and_mutation(self):
        self.assertEqual(model.validate_static_evidence()['windows'], 13)
        hero_sql = bytes.fromhex(model.STATIC_WINDOWS[0xe2830]).decode('ascii')
        self.assertIn('nickname=%d', hero_sql)
        self.assertIn('revive_zone_idx=%d', hero_sql)
        self.assertIn('switch_number, success_count', bytes.fromhex(model.STATIC_WINDOWS[0xe121c]).decode('ascii'))
        with self.assertRaises(ValueError):
            model.validate_static_evidence(b'wrong source')


if __name__ == '__main__':
    unittest.main()
