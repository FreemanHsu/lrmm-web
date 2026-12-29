"""Match recorded UI revivals, station receipts and the full S6 itinerary."""


def verify_reentry_events(revivals,events):
    def order(rows):
        for seat in (0,1):
            versions=[v for index,v,_,_ in rows if index==seat]
            assert versions==sorted(set(versions))
        return sorted(rows)
    expected=[(r['seat'],r['version'],r['fare_version'],40) for r in revivals if 'fare_version' in r]
    observed=[(e['seat'],e['revival'],e['version'],e['cost']) for e in events if e['event']=='island reentry']
    assert order(expected)==order(observed)


def verify_travel(r,lead,revivals=()):
    # Both players first take the two tours and then repeat the island
    # crossing for its gates. Only the lead tests a lost fare receipt.
    destinations=['130','111','111']+(['130'] if lead else [])
    expected=[leg for z in destinations for leg in [('057',z),(z,'057')]]
    extra={}
    for death in revivals:
        v=death['version']
        result,=[text for version,text in r['operations'] if version==v]
        fee=death['fee']
        assert result==death['result'] and f'已在马吉利塔复活，支付 {fee} GP' in result
        # The separate fee ledger includes zero fees and simultaneous
        # kill credits. verify_revivals checks the net change independently.
        assert fee==min(30,(death['gold']+fee)//2)
        if death['origin'] in ('111','112','113','114','130'):
            station='130' if death['origin']=='130' else '111'
            ride=death['fare_version']
            assert ride==v+1 and ride not in extra
            leg,=[e for e in r['adventure'] if e['version']==ride]
            assert (leg['reason'],leg['origin'],leg['destination'])==('travel','057',station)
            fare,=[row for row in r['gp'] if row['version']==ride]
            assert fare['reason']=='travel' and fare['delta']==-40 and fare['balance_before']==death['gold']
            extra[ride]=station
        else:
            assert 'fare_version' not in death
    actual=[]
    for e in r['adventure']:
        if e['reason']!='travel':continue
        if e.get('version') in extra:
            assert actual and actual[-1]==('057',extra[e['version']])
            continue
        actual.append((e['origin'],e['destination']))
    assert actual==expected,(actual,expected)
