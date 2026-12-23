"""Pure re-analysis of navigation and resource observations."""

MAP='/maps/050/'
FILES=('world-data.js','ground-atlas.png','objects-atlas.png','movement.bin')
EXPECTED=dict(map='050',cell='215,30',layer='101',pets='3',peers='0',peerPets='0',moving='false')


def measure(sample,kind):
    nav,m,w=sample['nav'],sample['marks'],sample['world']
    assert kind in ('navigate','reload') and nav['type']==kind
    assert sample['active'] and sample['colors']>500
    assert all(w[k]==v for k,v in EXPECTED.items()) and w['player'] and int(w['entry'])>=1
    assert 0<nav['response']<=nav['dom']<=nav['load'] and nav['transferred']>0 and nav['decoded']>0
    assert nav['response']<=m['usable']<=m['center']
    if kind=='navigate':
        assert nav['response']<=m['lobby']<=m['select']<=m['usable']
    else:
        assert 'select' not in m
    files={}
    for name in FILES:
        r,=[r for r in sample['resources'] if r['path']==MAP+name]
        assert r['decoded']>0 and 0<=r['start']<=r['end']<=m['usable']+1
        assert r.get('status',200)==200
        if name=='movement.bin':
            assert r['decoded']==65536 and r['transferred']>0
        files[name]=dict(decoded=r['decoded'],transferred=r['transferred'],
                         zero_transfer=r['transferred']==0,delivery=r['delivery'],ms=r['end']-r['start'])
    return dict(navigation_ms=nav['load'],usable_ms=m['usable'],map_files=files,
                map_bytes=sum(r['transferred'] for r in files.values()),
                zero_transfer=[k for k,v in files.items() if v['zero_transfer']],
                focus_losses=[e for e in sample['events'] if not e['active']],
                visible_resources=len(sample['resources']))


def analyze(data):
    cold,hot=data['cold'],data['hot']
    first,second=measure(cold,'navigate'),measure(hot,'reload')
    assert all(cold['world'][k]==hot['world'][k] for k in ('entry','player'))
    assert all(first['map_files'][k]['decoded']==second['map_files'][k]['decoded'] for k in FILES)
    timing=data['process_ms']
    assert 0<timing['launch']<=timing['before_navigation']<=timing['observed_usable']
    assert data['login']==data['select']==data['logout']==1 and data['restored'] and not data['errors']
    assert data['clean'] and data['streams']['cold']>=2 and data['streams']['hot']>=1
    issues=[]
    if first['zero_transfer']:
        issues.append('cold zero-transfer resources')
    if not second['zero_transfer']:
        issues.append('no zero-transfer map resource on reload')
    if first['focus_losses'] or second['focus_losses']:
        issues.append('review visibility or focus')
    if data['streams']['cold']>3 or data['streams']['hot']!=1 or data['streams'].get('logout'):
        issues.append('review event stream reopenings')
    return dict(cold=first,hot=second,process_ms=timing,streams=data['streams'],review=issues,
                cold_lobby_ms=cold['marks']['lobby'],
                selected_to_usable_ms=cold['marks']['usable']-cold['marks']['select'])


def same_machine(a,b):
    for k in ('host','chrome','platform','viewport','screen','args','scripts','origin','catalog','schema','rules'):
        assert a[k]==b[k],k
