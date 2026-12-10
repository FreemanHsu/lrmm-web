"""Pure five-column matching; expected must be pinned to accepted actual evidence."""
def valid_expected(rows):
    if type(rows) is not list or not 2<=len(rows)<=32:return False
    if any(type(r) is not list or len(r)!=5 or any(type(v) is not int for v in r) for r in rows):return False
    h=rows[0]
    if h[0]!=0 or not 0<=h[1]<=0xffffffff or not 0<=h[2]<=65535 or h[3:]!=[0,1]:return False
    previous=0
    for r in rows[1:]:
        if r[0]!=1 or not previous<r[1]<=31 or not 0<=r[2]<=9 or not 0<=r[3]<=65535 or r[4]!=1:return False
        previous=r[1]
    return [1,3,0,0,1] in rows

def matching_rows(rows,expected):
    return valid_expected(expected) and valid_expected(rows) and rows==expected
