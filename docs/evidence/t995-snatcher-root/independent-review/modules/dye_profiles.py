"""Three original fixed hair dyes; current configuration verified by T784."""
from copy import deepcopy

_ROWS=((806,'靛蓝色染色药-头发',8569),(807,'棕色染色药-头发',23017),(808,'橄榄绿染色药-头发',22176))
FIELDS={'slot','item','count','option','option_level','duration','synergy','synergy_level'}

def dye_profiles():
    return [dict(profile_id=f'ordinary-dye-{item}-v1',item=item,name=name,target=3,quantity=1,color=color) for item,name,color in _ROWS]

def ordinary_dye(record,slot):
    if (type(slot)is not int or not 0<=slot<80 or type(record)is not dict or set(record)!=FIELDS
        or any(type(v)is not int for v in record.values()) or record['slot']!=slot or record['count']!=1
        or any(record[k]!=0 for k in FIELDS-{'slot','item','count'})):
        return None
    return next((deepcopy(p)for p in dye_profiles()if p['item']==record['item']),None)
