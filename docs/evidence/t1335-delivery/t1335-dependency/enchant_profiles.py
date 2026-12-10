"""T790/T804/T822/T1158/T1192/T1270/T1297/T1314/T1333 exact enchant subsets; deployment evidence is root-owned."""
from copy import deepcopy
FIELDS={'slot','item','count','option','option_level','duration','synergy','synergy_level'}
PROFILE={'profile_id':'refined-hit-stone-875-v1','material_item':875,'target_items':[201,5910],
         'quantity':1,'option':1,'option_level':1,'random':False}

RANDOM_PROFILE={'profile_id':'ordinary-hit-stone-311-v1','material_item':311,'target_items':[201,5910],
                'quantity':1,'option':1,'option_level':1,'random':True}

UPGRADE_PROFILE={'profile_id':'ordinary-option-upgrade-319-v1','material_item':319,'target_items':[201],
                 'quantity':1,'option':1,'option_level':2,'random':True}

ATTACK_PROFILE={'profile_id':'refined-attack-stone-876-v1','material_item':876,'target_items':[201,5910],
                'quantity':1,'option':2,'option_level':1,'random':False}

EVASION_PROFILE={'profile_id':'refined-evasion-stone-877-v1','material_item':877,'target_items':[201,5910],
                 'quantity':1,'option':4,'option_level':1,'random':False}

STRENGTH_PROFILE={'profile_id':'refined-strength-stone-878-v1','material_item':878,'target_items':[201,5910],
                  'quantity':1,'option':8,'option_level':1,'random':False}

AGILITY_PROFILE={'profile_id':'refined-agility-stone-879-v1','material_item':879,'target_items':[201,5910],
                 'quantity':1,'option':16,'option_level':1,'random':False}

ACCURACY_PROFILE={'profile_id':'refined-accuracy-stone-880-v1','material_item':880,'target_items':[201,5910],
                  'quantity':1,'option':32,'option_level':1,'random':False}

WISDOM_PROFILE={'profile_id':'refined-wisdom-stone-881-v1','material_item':881,'target_items':[201,5910],
                'quantity':1,'option':64,'option_level':1,'random':False}

def enchant_capability(material_item=875):
    if type(material_item)is not int or material_item not in (875,311,319,876,877,878,879,880,881):raise ValueError('Unsupported enchant material')
    return deepcopy({875:PROFILE,311:RANDOM_PROFILE,319:UPGRADE_PROFILE,876:ATTACK_PROFILE,877:EVASION_PROFILE,878:STRENGTH_PROFILE,879:AGILITY_PROFILE,880:ACCURACY_PROFILE,881:WISDOM_PROFILE}[material_item])

def enchant_capabilities():return {'profiles':[enchant_capability(item) for item in (875,311,319,876,877,878,879,880,881)]}

def ordinary_record(record,slot,material=False):
    if (type(slot)is not int or not 0<=slot<80 or type(record)is not dict or set(record)!=FIELDS
        or any(type(v)is not int for v in record.values()) or record['slot']!=slot
        or any(record[k]!=0 for k in FIELDS-{'slot','item','count'})):return False
    return record['item']in(875,311,319,876,877,878,879,880,881) and 1<=record['count']<=999 if material else record['item']in(201,5910)and record['count']==1

def enchant_target(record,slot,material_item=875):
    """Match the exact before-image to its material, without widening old targets."""
    if type(material_item)is not int or material_item not in (875,311,319,876,877,878,879,880,881):return False
    if material_item!=319:return ordinary_record(record,slot)
    if (type(slot)is not int or not 0<=slot<80 or type(record)is not dict or set(record)!=FIELDS
        or any(type(v)is not int for v in record.values()) or record['slot']!=slot):return False
    return (record['item']==201 and record['count']==1 and record['option']==1
            and record['option_level']==1 and all(record[k]==0 for k in ('duration','synergy','synergy_level')))
