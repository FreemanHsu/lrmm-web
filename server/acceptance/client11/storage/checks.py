"""Ordinary inventory controls, observed state, and natural mix outcomes."""
from server.acceptance.s8b import levels
from server.acceptance.client11.workshop.main import projected
from .main import loadout

ui,market,battle,pets=levels.ui,levels.market,levels.battle,levels.pets


def game(p):
    return levels.snapshot(p)['world']['game']


def reject(w,p,control,code,message):
    before=levels.snapshot(p)
    result=battle.command(p,control,409)
    assert result['code']==code
    p.locator('#economy-status').filter(has_text=message).wait_for()
    ui.shot(p,'denied-'+control)
    after=levels.snapshot(p)
    assert projected(before)==projected(after)
    w.note('denied',control=control,code=code,version=game(p)['version'])


def purchase(p,qty):
    p.locator('#shop-open').click()
    market.fill(p,'shop-buy input[data-slot="5"]',qty)
    assert '整单绑定' in p.locator('#buy-total').inner_text()
    prior=market.gold(p)
    levels.cmd(p,'buy-submit')
    assert market.gold(p)==prior-100*qty


def capacity(w,p,name):
    market.panel(p)
    original=market.choose(p,8344)
    market.fill(p,'item-amount',3)
    market.fill(p,'item-slot',80)
    levels.cmd(p,'item-split')
    split=[v for v in game(p)['bag'] if v['kind']==8344]
    assert len(split)==2 and all(v['bound'] for v in split)
    keep,=[v for v in split if v['id']==original and v['qty']==7]
    new,=[v for v in split if v['id']!=original and v['qty']==3 and v['slot']==79]
    ui.shot(p,'split')
    p.locator(f'#game-bag [data-id="{new["id"]}"] button').click()
    market.fill(p,'item-slot',keep['slot']+1)
    market.fill(p,'item-amount',3)
    levels.cmd(p,'item-merge')
    assert [v for v in game(p)['bag'] if v['kind']==8344]==[dict(keep,qty=10)]
    market.choose(p,8345)
    market.fill(p,'item-slot',30)
    levels.cmd(p,'item-move')
    assert market.items(p,8345).first.get_attribute('data-slot')=='29'
    levels.cmd(p,'item-sort')
    p.locator('#storage-open').click()
    for control,amount,expected in [('bank-in',1000,1000),('bank-out',400,600)]:
        market.fill(p,'bank-amount',amount)
        levels.cmd(p,control)
        economy=game(p)['economy']
        assert int(economy['bank'])==economy['bound_bank']==expected
        assert market.gold(p)==economy['bound_gold']==25000-expected
        w.note(control,bank=expected,bound=expected)
    purchase(p,1)
    market.panel(p,False)
    belt,=[v for v in game(p)['bag'] if v['kind']==1330 and v['bound']]
    a,b,c=[v['id'] for v in pets.roster(p) if v['place']=='team']
    pets.pet(p,a,'equip')
    pets.pet(p,a,'vault',78)
    pets.pet(p,b,'vault',79)
    assert len([v for v in pets.roster(p) if v['place']=='vault'])==80
    p.locator('#pet-list').select_option(c)
    p.locator('#pet-slot').fill('')
    assert p.locator('#pet-vault').is_disabled()
    ui.shot(p,'pet-full')
    pets.pet(p,c,'vault',78)
    assert pets.byid(p,a)['place']=='team' and pets.byid(p,a)['gearId']==belt['id']
    pets.pet(p,c,'team',0)
    pets.pet(p,b,'team',1)
    pets.pet(p,a,'unequip')
    assert [v['id'] for v in game(p)['bag'] if v['kind']==1330 and v['bound']]==[belt['id']]
    w.note('pet-vault-full',belt=belt['id'],restored=True)
    market.panel(p)
    slots=80-len(game(p)['bag'])
    purchase(p,slots)
    assert len(game(p)['bag'])==80
    # Nonstackable pet belts cost 100 GP and retain their individual IDs.
    for batch in (slots+1,80-slots-1):
        if market.count(p,1330)==0:
            purchase(p,batch)
        p.locator('#storage-open').click()
        assert market.count(p,1330)==batch
        for i in range(batch):
            if i and i%12==0:
                p.locator('#storage-open').click()
            market.choose(p,1330)
            levels.cmd(p,'item-deposit')
    full=game(p)['economy']['vault']
    assert len(full)==len({v['id'] for v in full})==80
    assert all(v['kind']==1330 and v['bound'] and v['qty']==1 for v in full)
    assert '80 / 80' in p.locator('#vault-capacity').inner_text()
    market.choose(p,8344)
    reject(w,p,'item-deposit','VAULT_FULL','仓库已满')
    assert market.count(p,1330)==0
    purchase(p,1)
    market.panel(p,False)
    pets.pet(p,a,'equip')
    worn=pets.byid(p,a)['gearId']
    assert worn and worn!=belt['id']
    market.panel(p)
    purchase(p,80-len(game(p)['bag']))
    assert len(game(p)['bag'])==80
    p.locator('#pet-list').select_option(a)
    reject(w,p,'pet-unequip','FULL','背包已满')
    assert pets.byid(p,a)['gearId']==worn
    market.fill(p,'shop-buy input[data-slot="5"]',1)
    reject(w,p,'buy-submit','FULL','背包已满')
    p.locator('#storage-open').click()
    stored=market.choose(p,1330,0,'vault-list')
    reject(w,p,'item-withdraw','FULL','背包已满')
    # Free one slot through a bound-stack sale. Recover the same stored item.
    p.locator('#shop-open').click()
    p.locator('#shop-sell input[data-kind="8344"]').fill('10')
    prior=market.gold(p)
    levels.cmd(p,'sell-submit')
    assert market.gold(p)==game(p)['economy']['bound_gold']==prior+50
    market.panel(p,False)
    pets.pet(p,a,'unequip')
    recovered=[item for item in game(p)['bag'] if item['id']==worn]
    assert len(recovered)==1 and recovered[0]['bound'] and recovered[0]['kind']==1330
    assert not pets.byid(p,a).get('gearId')
    # Equip chooses the first compatible belt, not necessarily the last one removed.
    pool={item['id'] for item in game(p)['bag']}
    pets.pet(p,a,'equip')
    equipped=pets.byid(p,a)['gearId']
    assert equipped in pool and {item['id'] for item in game(p)['bag']}==pool-{equipped}
    w.note('pet-unequip-retry',returned=worn,equipped=equipped)
    market.panel(p)
    p.locator('#storage-open').click()
    assert market.choose(p,1330,0,'vault-list')==stored
    levels.cmd(p,'item-withdraw')
    g=game(p)
    assert len(g['bag'])==80 and len(g['economy']['vault'])==79
    assert any(v['id']==stored and v['bound'] for v in g['bag'])
    assert len({v['id'] for v in g['bag']+g['economy']['vault']})==159
    ui.shot(p,'released')
    return dict(bag_full=80,vault_full=80,pet_vault_full=80,bank=600,bound_sale=50,
                wallet=market.gold(p),vault_after=79,restored_item=stored,worn=equipped,returned_belt=worn,full_unequip="FULL")


def outfit(w,p,name):
    market.panel(p)
    initial=game(p)['economy']
    assert not initial['gear'] and not initial['sets']
    for k in (5980,5981,5982):
        market.choose(p,k)
        levels.cmd(p,'item-equip')
        current=game(p)['economy']
        assert bool(current['sets'])==(k==5982)
    full=current
    bonus,=full['sets']
    assert bonus['id']=='garnet' and bonus['stats']==[0,5,0,2,0,0]
    assert '石榴石套装' in p.locator('#gear-effective').inner_text()
    ui.shot(p,'set-3')
    levels.cmd(p,'unequip-gloves')
    partial=game(p)['economy']
    assert not partial['sets'] and '套装' not in p.locator('#gear-effective').inner_text()
    delta=[full['effective'][key]-partial['effective'][key] for key in ('str','dex','aim','luck')]
    assert delta==[0,8,11,6]
    ui.shot(p,'set-2')
    market.choose(p,5982)
    levels.cmd(p,'item-equip')
    restored=game(p)['economy']
    assert all(restored[k]==full[k] for k in ('gear','effective','sets'))
    return dict(bonus=bonus,full=full['effective'],partial=partial['effective'],delta=delta)


def resale(w,p,hat):
    market.panel(p)
    p.locator('#storage-open').click()
    uid=hat['id']
    for place,action,dest in [('game-bag','item-deposit','vault-list'),('vault-list','item-withdraw','game-bag')]:
        assert market.choose(p,230,0,place)==uid
        levels.cmd(p,action)
        p.locator(f'#{dest} li[data-id="{uid}"][data-upgrade="10"]').wait_for()
        g=game(p)
        entry,=[v for v in (g['bag'] if dest=='game-bag' else g['economy']['vault']) if v['id']==uid]
        for key in ('kind','qty','id','bound','upgrade','misses'):
            assert entry.get(key)==hat.get(key)
        ui.shot(p,action)
    p.locator('#shop-open').click()
    line=p.locator(f'#shop-sell input[data-id="{uid}"]')
    assert line.get_attribute('data-price')=='5'
    line.fill('1')
    before=game(p)
    gp=market.gold(p)
    p.locator('#sell-submit').click()
    p.locator('#sale-details').filter(has_text='+10').wait_for()
    ui.shot(p,'sale')
    receipt=battle.command(p,'sell-confirm')
    after=game(p)
    assert not market.count(p,230) and market.gold(p)==gp+5
    assert after['economy']['bound_gold']==before['economy']['bound_gold']
    assert receipt['version']==before['version']+1==after['version']
    assert not any(v['id']==uid for v in after['economy']['vault']+after['bag'])
    return dict(instance=uid,price=5,wallet_before=gp,wallet_after=gp+5,version=receipt['version'])


def fusion(w,p,name):
    ids=loadout(game(p)['pets']['list'])
    failures=0
    for pair in range(39):
        main,sub=ids[2*pair:2*pair+2]
        pets.pet(p,main,'pocket',0)
        pets.pet(p,sub,'pocket',1)
        a,b=p.locator('#pet-main'),p.locator('#pet-sub')
        a.select_option(sub)
        b.select_option(main)
        assert p.locator('#pet-mix').is_disabled()
        assert '此方向暂无可用配方' in p.locator('#pet-preview').inner_text()
        for misses in range(3):
            state=game(p)
            before=state['pets']
            row,=[x for x in before['previews'] if (x['main'],x['sub'])==(main,sub)]
            assert row['allowed'] and row['bound'] and row['kind']==53
            assert row['misses']==misses and row['prior_bound']==(misses>0)
            assert row['guaranteed']==(misses==2) and row['cost']==100
            assert row['chance']==(100 if misses==2 else 80+min(pair,10))
            a.select_option(main)
            b.select_option(sub)
            preview=p.locator('#pet-preview').inner_text()
            assert f'连续失败 {misses} 次' in preview and f"成功率 {row['chance']}%" in preview
            assert '产物绑定' in preview and ('本次必成' in preview)==(misses==2)
            if misses:
                assert '继承此前绑定' in preview
                ui.shot(p,f'mix-{name}-{pair}-{misses}')
            money=market.gold(p)
            p.locator('#pet-mix').click()
            ack=battle.command(p,'pet-confirm')
            updated=game(p)
            after=updated['pets']
            assert ack['version']==state['version']+1==updated['version']
            assert money-100==market.gold(p)==updated['economy']['bound_gold']
            w.note('mix',seat=name,pair=pair,prior_misses=misses,offer=row,receipt=ack)
            if '失败' in ack['result']:
                assert misses<2 and after['list']==before['list']
                assert after['mix_skill']==before['mix_skill']
                failures+=1
                continue
            assert '成功' in ack['result']
            previous={v['id'] for v in before['list']}
            assert previous-{v['id'] for v in after['list']}=={main,sub}
            child,=[v for v in after['list'] if v['id'] not in previous]
            assert child['kind']==53 and child['bound'] and child['level']==row['level']
            assert child['bonus']==row['bonus'] and child.get('iv',0) in range(-8,9)
            assert after['mix_skill']==min(10,before['mix_skill']+1)
            pets.pet(p,child['id'],'vault',pair*2)
            if misses==2:
                ui.shot(p,'guaranteed-'+name)
                return dict(guaranteed=True,failures=failures,successes=pair+1,terminal=child['id'])
            break
        else:
            raise AssertionError('guaranteed mix did not succeed')
    return dict(guaranteed=False,failures=failures,successes=39)
