"""T790/T804 exact original enchant subsets; deployment evidence is root-owned."""
from copy import deepcopy
FIELDS={'slot','item','count','option','option_level','duration','synergy','synergy_level'}
PROFILE={'profile_id':'refined-hit-stone-875-v1','material_item':875,'target_items':[201,5910],
         'quantity':1,'option':1,'option_level':1,'random':False}

RANDOM_PROFILE={'profile_id':'ordinary-hit-stone-311-v1','material_item':311,'target_items':[201,5910],
                'quantity':1,'option':1,'option_level':1,'random':True}

def enchant_capability(material_item=875):
    if type(material_item)is not int or material_item not in (875,311):raise ValueError('Unsupported enchant material')
    return deepcopy(PROFILE if material_item==875 else RANDOM_PROFILE)

def enchant_capabilities():return {'profiles':[enchant_capability(),enchant_capability(311)]}

def ordinary_record(record,slot,material=False):
    if (type(slot)is not int or not 0<=slot<80 or type(record)is not dict or set(record)!=FIELDS
        or any(type(v)is not int for v in record.values()) or record['slot']!=slot
        or any(record[k]!=0 for k in FIELDS-{'slot','item','count'})):return False
    return record['item']in(875,311) and 1<=record['count']<=999 if material else record['item']in(201,5910)and record['count']==1
