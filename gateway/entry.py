"""Bounded 1707 login/map parsers. Offsets are from the original EXE handlers."""
import hashlib
import struct
from skill_effects import skill_effect_snapshot
from remote_presence import read_remote_entry

class Reader:
    def __init__(self, data): self.data, self.pos = data, 0
    def take(self, n):
        if n < 0 or self.pos+n > len(self.data): raise ValueError('Truncated protocol record')
        value=self.data[self.pos:self.pos+n]; self.pos+=n; return value
    def u8(self): return self.take(1)[0]
    def u16(self): return int.from_bytes(self.take(2),'little')
    def u32(self): return int.from_bytes(self.take(4),'little')
    def string(self, limit=128):
        end=self.data.find(b'\0',self.pos,min(len(self.data),self.pos+limit))
        if end<0: raise ValueError('Unterminated protocol string')
        return self.take(end-self.pos+1)[:-1].decode('gb18030',errors='replace')
    def finish(self):
        if self.pos!=len(self.data): raise ValueError('Unexpected protocol tail')

def servers(body):
    r=Reader(body); assert r.u8()==0x16
    result=[]
    for _ in range(r.u8()):
        result.append({'id':r.u8(),'name':r.take(17).split(b'\0')[0].decode('gb18030'),
                       'load':r.u16(),'enabled':r.u8(),'address':r.take(16).split(b'\0')[0].decode('ascii'),'port':r.u16()})
    r.finish(); return result

def characters(body):
    r=Reader(body); assert r.u8()==2
    result=[]
    for _ in range(r.u8()):
        a={'slot':r.u8(),'name':r.string(13),'type':r.u8(),'level':r.u16()}
        a['stats']=[r.u16() for _ in range(3)]; a['status']=r.u8();a['status_time']=r.u32()
        a['pets']=[{'slot':r.u8(),'resource':r.u16()} for _ in range(r.u8())]; result.append(a)
    r.finish();return result

def map_entry(body,received_ms):
    r=Reader(body); assert r.u8()==0x66
    tick,entity=r.u32(),r.u16(); record=r.take(106)
    appearance=r.u16(); guild={'id':r.u16(),'name':r.string(17),'rank':r.u8()}
    # Preserve legacy public keys while validating the evidenced complete tail.
    rows=skill_effect_snapshot(r.take(len(body)-r.pos));r.finish()
    effects=[{'kind':row['skill'],'slot':row['effect']} for row in rows]
    return {'map':f'{int.from_bytes(record[14:16],"little"):03d}',
            'clock':{'server_tick':tick,'received_ms':received_ms,'source':'map_entry'},
            'player':{'entity_id':entity,'name':record[:13].split(b'\0')[0].decode('gb18030'),
                      'type':record[13],'cell':list(record[16:18]),'level':int.from_bytes(record[18:20],'little'),
                      'gold':int.from_bytes(record[20:24],'little'),
                      # T761 MakeHeroPacketData: unsigned u64; keep JS precision.
                      'experience':str(int.from_bytes(record[26:34],'little')),
                      'base_experience':str(int.from_bytes(record[34:42],'little')),
                      'next_experience':str(int.from_bytes(record[42:50],'little')),
                      # T396: same XHERO+0xb6 / client+0x312 field as BC03.
                      'free_points':int.from_bytes(record[97:99],'little'),
                      'nickname':int.from_bytes(record[104:106],'little'),
                      'budget':record[50],'stats':list(struct.unpack_from('<14H',record,51)),
                      'color':int.from_bytes(record[24:26],'little'),'appearance':appearance,'guild':guild,'effects':effects},
            'pets':{},'entities':{},'initial_sections':{}}

def pet_entry(body):
    if len(body)!=121 or body[0]!=0x67:raise ValueError('Invalid pet record')
    b=body[1:]
    if not ((b[0]==0 and b[1]<3) or (b[0]==1 and b[1]<20)):
        raise ValueError('Invalid pet storage or slot')
    return {'storage':b[0],'slot':b[1],'resource':int.from_bytes(b[2:4],'little'),
            'name':b[4:29].split(b'\0')[0].decode('gb18030',errors='replace'),
            # T223: server H+0x2e -> record35:u16 -> client object+0x146.
            'level':int.from_bytes(b[35:37],'little'),
            'budget':b[61],'stats':list(struct.unpack_from('<14H',b,62)),
            # T020: raw byte shared with ground-core variant; business meaning unknown.
            'sex':b[29],'variant':b[30],'record91':b[91],'record_hex':b.hex(),'raw_hash':hashlib.sha256(b).hexdigest()}

def entity_entry(body):
    if body and body[0]==0x6c:
        if len(body)<21:raise ValueError('Truncated moving entity')
        a,b=struct.unpack_from('<HH',body,1)
        e={'kind':a>>13,'id':a&8191,'resource':b>>5,'budget':b&31,'status':body[5],
           'cell':list(body[6:8]),'target':list(body[8:10]),'deadline':int.from_bytes(body[10:14],'little'),
           'level':int.from_bytes(body[14:16],'little')}
        if e['kind'] in (0,1,2,3):e.update(read_remote_entry(Reader(body[21:]),body[0],e))
        e['key']=f'{e["kind"]}:{e["id"]}'
        if e['kind']==4:
            if len(body)<26:raise ValueError('Truncated moving monster health')
            e['hp'],e['max_hp']=struct.unpack_from('<HH',body,21)
        return e
    if len(body)<15 or body[0] not in (0x6a,0x6b):raise ValueError('Invalid entity record')
    a,b=struct.unpack_from('<HH',body,1)
    e={'kind':a>>13,'id':(a>>3)&1023,'direction':a&7,'resource':b>>5,'budget':b&31,
       'status':body[5],'cell':list(body[6:8]),'level':int.from_bytes(body[8:10],'little')}
    if e['kind']==5 and len(body)<16:raise ValueError('Truncated NPC extra byte')
    if e['kind'] in (0,1,2,3):e.update(read_remote_entry(Reader(body[15:]),body[0],e))
    e['key']=f'{e["kind"]}:{e["id"]}'
    if e['kind']==4:
        if len(body)<20:raise ValueError('Truncated monster health')
        e['hp'],e['max_hp']=struct.unpack_from('<HH',body,15)
    return e

def entity_motion(body):
    if len(body)!=12 or body[0]!=0x78:raise ValueError('Invalid entity movement')
    a=int.from_bytes(body[1:3],'little')
    return {'key':f'{a>>13}:{a&8191}','budget':body[3],'cell':list(body[4:6]),
            'target':list(body[6:8]),'deadline':int.from_bytes(body[8:12],'little')}

# Shared bounded parser preserves raw IDs for generic dialog sessions.
from npc import npc_dialog
