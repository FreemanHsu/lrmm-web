"""Original ordinary8593 only, with T895 current configuration evidence.

This describes a permitted candidate, never a successful use or destination.
The server owns the saved return zone and may consume even on a failed move.
"""
from copy import deepcopy

FIELDS={'slot','item','count','option','option_level','duration','synergy','synergy_level'}
PROFILE={'profile_id':'ordinary-return-scroll-8593-v1','item':8593,
         'name':'回城卷轴（活动）','target':3,'quantity':1,'maximum_count':999,
         'destination':'server_saved_return_zone','client_delay_ms':0,
         'failure_may_consume':True}


def return_scroll_profile():
    return deepcopy(PROFILE)


def ordinary_return_scroll(record,slot):
    if (type(slot)is not int or not 0<=slot<80 or type(record)is not dict
            or set(record)!=FIELDS or any(type(v)is not int for v in record.values())
            or record['slot']!=slot or record['item']!=8593
            or not 1<=record['count']<=999
            or any(record[k]!=0 for k in FIELDS-{'slot','item','count'})):
        return None
    return return_scroll_profile()


def return_scroll_request(slot):
    if type(slot)is not int or not 0<=slot<80:
        raise ValueError('Invalid ordinary return-scroll source slot')
    return bytes((0x84,slot,3))
