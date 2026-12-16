"""Sanitized replay, no runtime journals or original client files needed."""
import _paths
from copy import deepcopy
import unittest

from review_pet_cast_pair import Mismatch, counts, finish, local, observer, outcome, single


def entity(number, key, generation, **fields):
    kind, actor = map(int, key.split(':'))
    return dict(id=number, type='entity', entity=dict(
        key=key, kind=kind, id=actor, entry_generation=generation, **fields))


def monster(number, generation):
    return entity(number, '4:56', generation, resource=73, status=0, hp=389,
                  cell=[78,225], target=[78,225])


def pets(number, mp):
    return dict(id=number, type='owner_pets', pets={'0:1':dict(
        generation=2, resource=327, stats=[0]*11+[mp,0,73])})


def operation(number):
    return dict(id=number, type='pet_target_operation', operation=dict(
        kind='pet_target', epoch=295, skill=15, level=3, request_id='synthetic',
        caster=dict(slot=1,generation=2,resource=327,level=42),
        target=dict(kind=4,id=56,generation=3,resource=73), expected=dict(mp=73,cost=16),
        status='confirmed' if number==7085 else 'pending', mp_observed=number>=7081,
        result_observed=number==7085, raw_result=1 if number==7085 else None,
        started_ms=1000, cooldown_until=6000 if number>=7078 else 0))


class CastPair(unittest.TestCase):
    def setUp(self):
        self.old = dict(player=dict(entity_id=17), entities={
            k:dict(entry_generation=g) for k,g in [('3:12',10),('1:12',12),('4:56',8)]})
        self.cast = dict(id=7675,type='skill_broadcast',entry_generation=48,bridge_ms=1038,
                         source_kind=1,source_id=12,target_kind=4,target_id=56,skill=15,level=3,raw_result=1)
        end = dict(id=7226,type='skill_effects_other',bridge_ms=4055,event=dict(
            kind=4,entity=56,action=1,effects=[dict(skill=15,effect=4)]))
        self.seen = [
            dict(type='entity_removed',id=7635,key='3:12'),
            dict(type='entity_removed',id=7637,key='1:12'),
            entity(7644,'3:12',26,cell=[77,224]),
            entity(7646,'1:12',28,cell=[77,224],owner_entry_generation=26,resource=327,level=42),
            monster(7672,8), self.cast, dict(deepcopy(end),id=7807)]
        self.sent = [
            pets(7072,73), operation(7076), operation(7078), pets(7080,57), operation(7081),
            monster(7084,3), operation(7085), dict(id=7087,type='skill_result',caster_kind=1,
                target_kind=4,target_id=56,skill=15,raw_result=1,bridge_ms=1051), end,
            dict(id=7249,type='attack_requested',target='4:56',target_entry_generation=3,bridge_ms=9737)]

    def replay(self):
        cast = single(self.seen,'skill_broadcast')
        observer(self.old,self.seen,cast,12)
        return finish(self.seen,self.sent,cast,*local(self.sent,cast))

    def test_separate_generations_one_cast(self):
        self.assertEqual(self.replay(),[38,51,3055,3055,8737])

    def test_attribution_requires_both_removals_and_control(self):
        for index in (0,1):
            with self.assertRaises(Mismatch):
                observer(self.old,self.seen[:index]+self.seen[index+1:],self.cast,12)
        for patch in (dict(source='1:12'),dict(source_id=17),dict(target_kind=3),dict(level=4)):
            with self.assertRaises(Mismatch):
                observer(self.old,self.seen,{**self.cast,**patch},12)
        for i,key,value in [(2,'kind',2),(3,'owner_entry_generation',10),
                            (3,'id',17),(4,'entry_generation',9),(4,'target',[78,226])]:
            rows = deepcopy(self.seen)
            rows[i]['entity'][key] = value
            with self.assertRaises(Mismatch):
                observer(self.old,rows,self.cast,12)

    def test_mp_and_result_both_required_for_same_request(self):
        for index,change in [(3,dict(id=7082)),(4,operation(7078)),
                             (5,monster(7084,4)),(7,dict(target_id=55)),(7,dict(raw_result=14))]:
            rows = deepcopy(self.sent)
            rows[index].update(change)
            with self.assertRaises(Mismatch):
                local(rows,self.cast)
        for patch in (dict(request_id='other'),dict(mp_observed=False),dict(started_ms=1001)):
            rows = deepcopy(self.sent)
            rows[6]['operation'].update(patch)
            with self.assertRaises(Mismatch):
                local(rows,self.cast)
        self.sent[3] = pets(7080,58)
        with self.assertRaises(Mismatch):
            self.replay()

    def test_duplicate_envelope_or_packet_count(self):
        for rows,idx in [(self.seen,5),(self.sent,7),(self.sent,8)]:
            rows.append(rows[idx])
            with self.assertRaises(Mismatch):
                self.replay()
            rows.pop()
        states = [dict(packet_counts={'zone:receive:154':n,'zone:receive:69':n}) for n in (5,6)]
        counts(states,(0,0,1,1))
        states[-1]['packet_counts']['zone:receive:154'] += 1
        with self.assertRaises(Mismatch):
            counts(states,(0,0,1,1))

    def test_late_hit_is_not_a_second_death_or_payment(self):
        states = [dict(world=dict(player=dict(experience=xp,level=31,gold=42))) for xp in ('1000','3000')]
        rows = [self.seen[4],self.seen[-1]]
        for i,(slot,damage,hp) in enumerate([(3,56,333),(0,90,243),(1,46,197),(2,18,179),(0,92,87),(1,52,0)]):
            mob = monster(7817+i*2,8)
            mob['entity'].update(hp=hp,status=int(hp==0))
            rows.append(mob)
            if hp==0:
                rows.extend([dict(id=7832,type='entity_state',key='4:56',status=1),
                             dict(id=7835,type='player_growth',actor_kind=3,experience=3000)])
            rows.append(dict(id=7818+i*2 if hp else 7839,type='combat',source=f'{slot}:12',target='4:56',
                             damage=damage,opcode=124,target_entry_generation=8,received_after_death=not hp))

        def check_observer(events):
            outcome(states,events,self.cast,caster=False)

        check_observer(rows)
        for index in (-1,-2,-3):
            with self.assertRaises(Mismatch):
                check_observer(rows+[rows[index]])
        for patch in (dict(received_after_death=False),dict(target_entry_generation=9),
                      dict(id=7833),dict(source='1:13')):
            with self.assertRaises(Mismatch):
                check_observer(rows[:-1]+[{**rows[-1],**patch}])
        states[-1]['world']['player']['gold'] += 1
        with self.assertRaises(Mismatch):
            check_observer(rows)

    def test_effect_and_later_attack_must_use_original_target(self):
        for attack in (dict(bridge_ms=4040),dict(target_entry_generation=4),dict(target='4:57')):
            rows = deepcopy(self.sent)
            rows[-1].update(attack)
            with self.assertRaises(Mismatch):
                finish(self.seen,rows,self.cast,*local(rows,self.cast))
        self.seen[-1]['event']['entity'] = 57
        with self.assertRaises(Mismatch):
            self.replay()
