"""T1602 one reviewed907 attack predecessor; not a general combat recovery rule."""
from copy import deepcopy
import hashlib,json
from owner_pet_positive_assets import require,equal,g
from owner_attack_predecessor import attack_predecessor
from owner_attack_timeline import EVENTS
from pet_view import PetView

ACTUAL907_INPUT_SHA256='0857cbfd1245afd2cc4a0deaa3def0fe5168620a760b5d564a317c375b8e8d6c'

def reviewed_attack_reentry(previous,rows,value,*,tail_end_ms):
    require(type(value)is dict and set(value)=={'before','bodies','replies','events','proof'},'Exact reviewed automatic-attack evidence family')
    require(type(previous['epoch'])is int and previous['epoch']==907,'Only the reviewed907 predecessor')
    binding=dict(before=value['before'],last=previous,bodies=value['bodies'],replies=value['replies'],rows=rows,events=value['events'],end_ms=tail_end_ms)
    digest=hashlib.sha256(json.dumps(binding,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    require(digest==ACTUAL907_INPUT_SHA256,'Exact reviewed907 original inputs, not supplied verified flags')
    proof=attack_predecessor(value['before'],previous,value['bodies'],value['replies'],rows,value['events'],end_ms=tail_end_ms)
    require(equal(proof,value['proof']),'Full T1599 proof must reproduce before use')
    require(proof['tail']['raw']==[rows[-1]]and rows[-1]['data']=='783a800231d130d280a8201f','Only original907 one remote78 tail')
    return dict(proof=proof,before_pets=deepcopy(value['before']['world']['pets']),position=dict(
        kind='automatic_attack75',target=deepcopy(proof['target']),old_cached_cell=deepcopy(proof['cached_cell']),actual_reported_start=deepcopy(proof['last_wire_cell']),
        motion_revision=previous['latest'][0]['motion_revision'],movement_after_ms=proof['updates'][-1]['raw']['received_ms'],local_completion_verified=False,server_arrival_verified=False,persistence_verified=False))


def experience_origin_expected(key,old,new_origin,attack):
    """Expected comparison bytes only; never rewrite old/new raw or public state.
    This map is available only after reviewed_attack_reentry's complete proof.
    """
    raw=g.origin_bytes(old);expected=bytearray(raw)
    require(equal(old,attack['proof']['tail']['pets'][key]),'XP mapping must use exact replayed final pet')
    rows=[e for e in attack['proof']['xp']if e['actor']in(1,2) and key=='0:'+str(e['actor'])]
    if not rows:return raw,None
    require(len(rows)==1,'Unique actual B6 for this pet')
    event=rows[0];actor=event['actor'];before=attack['before_pets'][key]
    require(type(actor)is int and old['storage']==before['storage']==0 and old['slot']==before['slot']==actor
            and type(old['generation'])is int and old['generation']==before['generation']
            and old['resource']==before['resource']==(2035 if actor==1 else 2034),'Same original active slot/resource/generation')
    require(g.origin_bytes(before)==raw,'Original120B is immutable through actual B6')
    b=bytes.fromhex(event['raw']['data']);require(event['raw']['epoch']==907 and len(b)==10 and b[:2]==bytes([0xb6,actor]),'Exact original907 actor B6')
    value=int.from_bytes(b[2:],'little')
    require(event['before']==before['experience']==str(int.from_bytes(raw[37:45],'little'))
            and event['after']==old['experience']==str(value) and value-int(event['before'])==300,'Only actual907 proved plus300')
    new=PetView.from_packet(b'\x67'+new_origin).public()['view']
    require(new['storage']==0 and new['slot']==actor and new['resource']==old['resource'],'New67 exact active address/resource')
    require(new['experience']==old['experience']and new['base_experience']==old['base_experience']and new['next_experience']==old['next_experience'],'New67 exact full XP projection; no arbitrary eight-byte exception')
    expected[37:45]=b[2:]
    return bytes(expected),dict(key=key,source_generation=old['generation'],resource=old['resource'],raw_b6=deepcopy(event['raw']),
        old_origin_experience=event['before'],last_observed_experience=event['after'],new67_experience=new['experience'],
        before_origin=raw.hex(),after_origin=new_origin.hex(),offsets=[i for i in range(37,45)if raw[i]!=new_origin[i]],
        classification='actual_B6_to_new67_experience_bytes',persistence_verified=False)
