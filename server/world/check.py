"""Validate the isolated starter area without the image, research files or network."""
import json
from pathlib import Path

def check(data):
    assert (data['zone'],data['layer'],data['width'],data['height'])==(57,254,256,256)
    assert data['sha256']=='8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076'
    assert data['bounds']==[88,94,107,113]
    assert data['cells']==[[x,y] for x in range(88,95) for y in range(107,114)]
    assert data['spawn']==[91,110] and data['spawn'] in data['cells']

if __name__=='__main__':
    data=json.loads(Path(__file__).with_name('057.json').read_text())
    check(data)
    for change in [dict(spawn=[87,110]),dict(cells=data['cells'][:-1]),dict(zone=130)]:
        try:
            check({**data,**change})
        except AssertionError:
            continue
        raise ValueError('accepted bad map')
    print('057 layer 254: 49 cells, 1 spawn, 3 negative cases OK')
