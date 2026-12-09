"""Server-authoritative combat/items. See docs/research/combat-packets-evidence.txt."""
import struct
from entry import Reader

def item_record(r):
    b=r.take(12)
    return {'item':int.from_bytes(b[:2],'little'),'count':int.from_bytes(b[2:4],'little'),
            'option':b[4],'option_level':b[5],'duration':int.from_bytes(b[6:10],'little'),
            'synergy':b[10],'synergy_level':b[11]}

def inventory_entry(body):
    r=Reader(body)
    if r.u8()!=0x68:raise ValueError('Not an inventory snapshot')
    result={'pocket':{},'equipment':{}}
    for name,limit in [('pocket',80),('equipment',15)]:
        count=r.u8()
        if count>limit:raise ValueError('Inventory count out of bounds')
        for _ in range(count):
            slot=r.u8()
            if slot>=limit or str(slot)in result[name]:raise ValueError('Invalid inventory slot')
            result[name][str(slot)]={'slot':slot,**item_record(r)}
    r.finish();return result

def inventory_delta(body):
    r=Reader(body)
    if r.u8()!=0x85:raise ValueError('Not a pocket update')
    slot,mode=r.u8(),r.u8()
    if slot>=80 or mode not in (0,1,2):raise ValueError('Invalid pocket update')
    item={'slot':slot,**item_record(r)}if mode==1 else None
    r.finish();return slot,item

def ground_entry(body):
    if len(body)!=11 or body[0]!=0x70:raise ValueError('Invalid ground item')
    identity,item,count,x,y=struct.unpack_from('<HIHBB',body,1)
    result={'id':identity&8191,'kind':identity>>13,'cell':[x,y]}
    if result['kind']==1:result.update(resource=item,variant=count)
    else:result.update(item=item,count=count)
    return result

def attack_request(target,actor=3):
    if type(target)is not int or not 0<=target<1024 or type(actor)is not int or not 0<=actor<=3:
        raise ValueError('Invalid attack target or actor')
    # Client 0x41c770 / 0x41c860; monster targets bypass CheckClientInfo.
    return struct.pack('<BHIB',0x7a,actor<<13|4<<10|target,0,0)

def attack_event(body,player_id):
    if len(body)==8 and body[0]==0x7b:
        packed,flags,damage,extra=struct.unpack_from('<HBHH',body,1)
        source=f'{packed>>13}:{player_id}';target=f'{(packed>>10)&7}:{packed&1023}'
    elif len(body)==10 and body[0]==0x7c:
        a,b,flags,damage,extra=struct.unpack_from('<HHBHH',body,1)
        source=f'{a>>13}:{a&8191}';target=f'{b>>13}:{b&8191}'
    else:raise ValueError('Invalid ordinary attack result')
    return {'source':source,'target':target,'flags':flags,'damage':damage,'extra':extra,'opcode':body[0]}
