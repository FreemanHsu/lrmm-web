"""rc6 observations, independent of Playwright and installations."""


def selection(data,uid):
    assert data['list']==uid and data['selected']==[uid] and not data['multiple']


def keys(rows):
    assert len(rows)>=9 and rows[0][0]=='fireball'
    for i,(skill,button,text) in enumerate(rows):
        assert button=='quick-'+skill
        assert text.startswith(str(i+1)+' ') if i<9 else not text[:1].isdigit()
    return rows


def single(before,after,uid,cell,actions):
    assert len(before)==3 and uid in before and cell not in before.values()
    assert after==dict(before,**{uid:cell})
    assert actions==[['pet_move',uid]]


def trace(events,first):
    codes=[(e[1],e[2]) for e in events if e[0]=='keydown']
    assert all(('Digit'+str(i),False) in codes for i in range(1,9))
    if first:
        assert ('Backquote',False) in codes
        assert all(('Digit'+str(i),True) in codes for i in range(1,9))
        assert any(e[0]=='click' and e[3] and e[4]=='card' for e in events)
        assert all(any(e[0]==t and e[1]==2 and e[4]=='world' for e in events)
                   for t in ['pointerdown','pointerup'])
        assert any(e[0]=='pointermove' and e[1]==2 and e[4]=='world' for e in events)
        assert ('Tab',False) in codes and any(e[1]=='Tab' and e[3] for e in events)
        assert any(e[0]=='pointerup' and e[1]==2 and e[4]=='quick-fireball' for e in events)
