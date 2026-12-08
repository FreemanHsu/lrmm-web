"""T790 exact original fixed enchant subset; deployment evidence is root-owned."""
from copy import deepcopy
FIELDS={'slot','item','count','option','option_level','duration','synergy','synergy_level'}
PROFILE={'profile_id':'refined-hit-stone-875-v1','material_item':875,'target_items':[201,5910],
         'quantity':1,'option':1,'option_level':1,'random':False}

def enchant_capability():return deepcopy(PROFILE)

def ordinary_record(record,slot,material=False):
    if (type(slot)is not int or not 0<=slot<80 or type(record)is not dict or set(record)!=FIELDS
        or any(type(v)is not int for v in record.values()) or record['slot']!=slot
        or any(record[k]!=0 for k in FIELDS-{'slot','item','count'})):return False
    return record['item']==875 and 1<=record['count']<=999 if material else record['item']in(201,5910)and record['count']==1
