"""INA 0x10000001 reader; field layout checked against the 1707 PE loader."""
import struct
from pathlib import Path

class FormatError(ValueError): pass

def parse_ina(path):
    return parse_ina_bytes(Path(path).read_bytes(), source=str(path))

def parse_ina_bytes(data, source="<bytes>"):
    """Parse the complete byte stream with the same strict EOF policy."""
    pos=0
    def take(size):
        nonlocal pos
        if pos+size>len(data): raise FormatError(f'{source}: truncated at {pos}, need {size}')
        value=data[pos:pos+size];pos+=size;return value
    def unpack(fmt): return struct.unpack(fmt,take(struct.calcsize(fmt)))
    magic,=unpack('<I')
    if magic!=0x10000001: raise FormatError('Unsupported INA version')
    enabled=list(take(8))
    names=[take(50).split(b'\0')[0].decode('cp949',errors='replace') for _ in range(8)]
    strides=list(unpack('<8I'));count,directions=unpack('<II');banks=list(unpack('<8I'))
    if not 1<=directions<=8 or count>256: raise FormatError('Invalid counts')
    actions=[]
    for _ in range(count):
        offset=pos;aid,steps=unpack('<II');direction_offsets=list(unpack('<'+'i'*directions))
        if not 1<=steps<=10000: raise FormatError('Invalid step count')
        timeline=[]
        for tick in range(steps):
            step_offset=pos;events=list(unpack('<5h'));layers=[]
            for layer in range(8):
                order=list(unpack('<'+'b'*directions))
                frame,rotation,u1,u2,u3,flags=unpack('<hbbbbB')
                layers.append(dict(layer=layer,order=order,frame=frame,rotation=rotation,
                                   raw_aux=[u1,u2,u3],flags=flags))
            timeline.append(dict(offset=step_offset,events=events,layers=layers))
        actions.append(dict(id=aid,offset=offset,direction_offsets=direction_offsets,steps=timeline))
    if pos!=len(data): raise FormatError(f'Unexpected tail: {len(data)-pos} bytes')
    return dict(source=Path(source).name,size=len(data),enabled=enabled,names=names,
                strides=strides,banks=banks,directions=directions,actions=actions)

def resolve(ina,action,step,layer,direction):
    """1707 draw path 0x45b972..0x45ba3a; direction offsets are NOT loop flags."""
    rec=step['layers'][layer]
    d=(direction+action['direction_offsets'][direction]+rec['rotation'])%ina['directions']
    bank=d;mirror=False;banks=ina['banks'][layer]
    if banks and d>=banks:
        if banks<=1: raise FormatError('Cannot reflect a one-bank sprite')
        bank=banks-1-d%(banks-1);mirror=True
    index=rec['frame']+(ina['strides'][layer]*bank if banks else 0)
    return index,mirror

def duration_ms(profile,step_index,speed=2):
    # 40 Hz logic; player 0x4187d4 alternates threshold by INA step parity.
    threshold=speed-(step_index&1) if profile=='player' else speed
    return max(1,threshold)*25
