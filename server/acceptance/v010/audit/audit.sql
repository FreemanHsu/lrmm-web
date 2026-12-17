\set ON_ERROR_STOP on
\set VERBOSITY sqlstate
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path = pg_catalog, public;
SET LOCAL jit = off;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '10min';
WITH
levels(kind,lv) AS (@SPECIES@),
quests(id,repeating) AS (@QUESTS@),
cores(kind,lim) AS (@CORES@),
recipes(a,b,c,ga,gb,fee) AS (@RECIPES@),
enhance(kind,unit,mat,qty) AS (@ENHANCE@),
craft(kind,fee,mat,qty) AS (@CRAFT@),
assets AS (SELECT a.*,p.gold,(state->>'version')::bigint v,(state->>'bank')::bigint bank,
 coalesce((state->>'bound_gold')::bigint,0) bg,coalesce((state->>'bound_bank')::bigint,0) bb
 FROM character_assets a JOIN progress p USING(character_id)),
ops AS (SELECT character_id,version,account,request_id,result FROM receipts WHERE kind='game'),
refs AS (
 SELECT character_id,version FROM gp_ledger UNION ALL SELECT character_id,version FROM revival_ledger
 UNION ALL SELECT character_id,version FROM pet_progress_ledger UNION ALL SELECT character_id,version FROM pet_ledger
 UNION ALL SELECT character_id,version FROM item_ledger WHERE NOT opening
 UNION ALL SELECT character_id,version FROM adventure_ledger UNION ALL SELECT character_id,version FROM collection_ledger
 UNION ALL SELECT character_id,version FROM reward_grants UNION ALL SELECT character_id,version FROM trade_sides
 UNION ALL SELECT character_id,version FROM kill_rewards UNION ALL SELECT character_id,version FROM kill_settlements
 UNION ALL SELECT picked_by,version FROM pickups),
cash AS (SELECT g.*,lag(balance_after) OVER w prev,lag(bank_after) OVER w prev_bank,
 lag(bound_after) OVER w prev_bg,lag(bound_bank_after) OVER w prev_bb,lead(version) OVER w nv
 FROM gp_ledger g WINDOW w AS (PARTITION BY character_id ORDER BY version)),
shares AS (SELECT s.*,cardinality(members) n,array_position(members,character_id::text) pos,
 floor(base_xp::numeric*(ARRAY[100,150,195,240,275,300])[cardinality(members)]/100) pool,
 (SELECT count(*) FROM jsonb_each(pet_xp)) pets,
 (SELECT coalesce(sum(value::numeric),0) FROM jsonb_each_text(pet_xp)) px
 FROM kill_settlements s),
split AS (SELECT *, (pos-1+n-share_cursor%n)%n idx FROM shares),
earn AS (SELECT character_id,version,sum(gp-forfeit_gp) earned FROM shares GROUP BY 1,2),
combat AS (SELECT character_id,version,earned,fee,wallet_after,wallet_before FROM earn FULL JOIN revival_ledger USING(character_id,version)),
live AS (
 SELECT character_id,'item' cat,x->>'id' id,x||jsonb_build_object('place','bag') obj FROM assets,jsonb_array_elements(state->'bag') x
 UNION ALL SELECT character_id,'item',x->>'id',x||jsonb_build_object('place','vault') FROM assets,jsonb_array_elements(state->'vault') x
 UNION ALL SELECT character_id,'item',value->>'id',value||jsonb_build_object('place',key) FROM assets,jsonb_each(state->'gear')
 UNION ALL SELECT character_id,'item',x#>>'{gear,id}',(x->'gear')||jsonb_build_object('place','pet:'||(x->>'id')) FROM assets,jsonb_array_elements(state->'pets') x WHERE x#>>'{gear,id}'<>''
 UNION ALL SELECT character_id,'pet',x->>'id',x FROM assets,jsonb_array_elements(state->'pets') x),
hist AS (
 SELECT character_id,version,'item' cat,item_id id,prior,current_state obj FROM item_ledger
 UNION ALL SELECT character_id,version,'pet',pet_id,prior,current_state FROM pet_ledger),
chain AS (SELECT h.*,lag(obj) OVER w prev,lag(version) OVER w pv,lead(version) OVER w nv FROM hist h
 WINDOW w AS (PARTITION BY character_id,cat,id ORDER BY version)),
last_state AS (SELECT h.character_id,cat,id,CASE WHEN b.version>=h.version THEN obj||'{"bound":true}'::jsonb ELSE obj END obj
 FROM chain h LEFT JOIN binding_openings b USING(character_id) WHERE nv IS NULL AND obj IS NOT NULL),
ad AS (SELECT *,lag(current_state) OVER w prev,lead(version) OVER w nv FROM adventure_ledger WINDOW w AS (PARTITION BY character_id ORDER BY version)),
pp AS (SELECT *,lag(pity_after) OVER w prev,lag(mix_after) OVER w pm,lead(version) OVER w nv FROM pet_progress_ledger WINDOW w AS (PARTITION BY character_id ORDER BY version)),
dex AS (SELECT *,lag(current_state) OVER w prev,lead(version) OVER w nv FROM collection_ledger WINDOW w AS (PARTITION BY character_id ORDER BY version)),
books AS (SELECT d.character_id,d.version,k,d.nv,
 coalesce(nullif(prior->k,'null'),'{}') old,coalesce(nullif(current_state->k,'null'),'{}') val,
 coalesce(nullif(prev->k,'null'),'{}') pv,prev IS NOT NULL has_prev,coalesce(nullif(state->k,'null'),'{}') actual
 FROM dex d JOIN assets USING(character_id) CROSS JOIN unnest(ARRAY['pet_dex','recipe_dex','mix_miss','mix_bound']) k),
materials AS (SELECT character_id,version,(prior->>'kind')::int kind,
 sum((prior->>'qty')::int-coalesce((current_state->>'qty')::int,0)) qty,
 bool_or(coalesce((prior->>'bound')::boolean,false) OR prior->>'place'<>'bag') bad
 FROM item_ledger JOIN gp_ledger USING(character_id,version)
 WHERE reason IN ('craft','enhance') AND prior IS NOT NULL AND (prior->>'qty')::int>coalesce((current_state->>'qty')::int,0) GROUP BY 1,2,3),
work AS (SELECT g.character_id,g.version,g.reason,-g.delta fee,g.bound_after<g.bound_before funded,o.result,
 i.prior,i.current_state obj,(i.current_state->>'kind')::int kind,coalesce((i.prior->>'upgrade')::int,0) u,
 coalesce((i.current_state->>'upgrade')::int,0) upgraded,coalesce((i.prior->>'misses')::int,0) m,
 coalesce((i.current_state->>'misses')::int,0) missed
 FROM gp_ledger g JOIN ops o USING(character_id,version) LEFT JOIN item_ledger i ON i.character_id=g.character_id AND i.version=g.version AND
 i.current_state IS NOT NULL AND (i.prior IS NULL OR i.current_state->>'qty'=i.prior->>'qty')
 WHERE reason IN ('craft','enhance')),
mix AS (SELECT g.character_id,g.version,g.delta,g.bound_after<g.bound_before funded,o.result,
 (SELECT count(*) FROM pet_ledger p WHERE p.character_id=g.character_id AND p.version=g.version AND p.current_state IS NULL) gone,
 (SELECT count(*) FROM pet_ledger p WHERE p.character_id=g.character_id AND p.version=g.version AND p.prior IS NULL) born,
 (SELECT count(*) FROM pet_ledger p WHERE p.character_id=g.character_id AND p.version=g.version) changes
 FROM gp_ledger g JOIN ops o USING(character_id,version) WHERE reason='pet_mix'),
moves AS (SELECT m.*,s.prior orig,s.obj remain,d.prior received,d.obj target FROM trade_moves m
 JOIN trade_sides a ON a.trade_id=m.trade_id AND a.character_id=m.sender
 JOIN trade_sides b ON b.trade_id=m.trade_id AND b.character_id=m.recipient
 LEFT JOIN hist s ON (s.character_id,s.version,s.cat,s.id)=(m.sender,a.version,m.category,m.source_id)
 LEFT JOIN hist d ON (d.character_id,d.version,d.cat,d.id)=(m.recipient,b.version,m.category,m.destination_id))
-- check asset_rows
SELECT count(*) FROM characters c LEFT JOIN assets a ON a.character_id=c.id LEFT JOIN positions p ON p.character_id=c.id
WHERE a.character_id IS NULL OR p.character_id IS NULL OR a.bg NOT BETWEEN 0 AND a.gold OR a.bb NOT BETWEEN 0 AND a.bank
-- check receipt_sequence
SELECT count(*) FROM assets a LEFT JOIN (SELECT character_id,min(version) lo,max(version) hi,count(*) n FROM ops GROUP BY 1) t USING(character_id)
WHERE coalesce(hi,0)<>v OR coalesce(n,0)<>v OR lo<>1
-- check missing_receipts
SELECT count(*) FROM refs LEFT JOIN ops USING(character_id,version) WHERE request_id IS NULL
-- check duplicate_receipts
SELECT count(*) FROM (SELECT account,request_id FROM ops GROUP BY 1,2 HAVING count(*)<>1 UNION ALL SELECT character_id::text,version::text FROM ops GROUP BY 1,2 HAVING count(*)<>1) t
-- check grant_state
SELECT count(*) FROM reward_grants FULL JOIN (SELECT character_id,key reward,value FROM assets,jsonb_each(state->'grants')) t USING(character_id,reward)
WHERE version IS NULL OR value IS DISTINCT FROM 'true'::jsonb
-- check duplicate_rewards
SELECT count(*) FROM (SELECT character_id,reward FROM reward_grants GROUP BY 1,2 HAVING count(*)>1) t
-- check cash_chain
SELECT count(*) FROM cash g LEFT JOIN binding_openings b USING(character_id) WHERE
 (g.prev IS NOT NULL AND (g.prev,g.prev_bank)<>(g.balance_before,g.bank_before))
 OR g.delta+g.counterpart<>0 OR g.bank_delta<>0 AND g.bank_delta+g.delta<>0
 OR (g.version>coalesce(b.version,-1) AND (g.bound_before IS NULL OR
 (g.prev_bg IS NOT NULL AND (g.prev_bg,g.prev_bb)<>(g.bound_before,g.bound_bank_before)) OR
 (g.prev_bg IS NULL AND b.version IS NOT NULL AND (g.bound_before,g.bound_bank_before)<>(b.wallet,(b.prior->>'bank')::bigint))))
-- check cash_terminal
SELECT count(*) FROM assets a LEFT JOIN cash g ON g.character_id=a.character_id AND g.nv IS NULL LEFT JOIN binding_openings b ON b.character_id=a.character_id
WHERE (a.gold,a.bank,a.bg,a.bb) IS DISTINCT FROM
 (coalesce(g.balance_after,b.wallet,0),coalesce(g.bank_after,(b.prior->>'bank')::bigint,0),coalesce(g.bound_after,b.wallet,0),coalesce(g.bound_bank_after,(b.prior->>'bank')::bigint,0))
-- check gross_revival
SELECT count(*) FROM combat c LEFT JOIN gp_ledger g USING(character_id,version) WHERE
 coalesce(earned,0)-coalesce(fee,0)<>coalesce(delta,0)
 OR fee IS NOT NULL AND (wallet_before-wallet_after<>fee OR fee>wallet_before/2
 OR g.reason<>'revival' OR wallet_after<>balance_after OR wallet_before<>balance_before+coalesce(earned,0)
 OR bound_after<>CASE WHEN bound_before>wallet_after THEN greatest(bound_before-fee,0) ELSE bound_before END)
 OR fee IS NULL AND (g.reason='revival' OR g.bound_before<>g.bound_after)
-- check revival_orphans
SELECT count(*) FROM gp_ledger LEFT JOIN revival_ledger USING(character_id,version) WHERE reason='revival' AND fee IS NULL
-- check kill_header
SELECT count(*) FROM (SELECT s.kill_id FROM shares s JOIN kill_rewards k USING(kill_id) GROUP BY 1 HAVING
 count(*)<>max(n) OR count(DISTINCT s.character_id)<>count(*) OR sum(s.gp)<>max(base_gp)
 OR NOT bool_or((k.character_id,k.version)=(s.character_id,s.version)) OR count(DISTINCT (s.members,s.base_gp,s.base_xp,s.species,s.mode,s.team_id,s.team_version,s.share_cursor,s.settled_at))<>1) t
-- check kill_shares
SELECT count(*) FROM split s WHERE pos IS NULL OR gp<>base_gp/n+(idx<base_gp%n)::int
 OR hero_xp+px<>floor(pool/n)+(idx<mod(pool,n))::int OR pets>3 OR px<>CASE WHEN pets=0 THEN 0 ELSE floor((hero_xp+px)/4) END
 -- Only the awarded IDs participate, including zero shares. Look up the team
 -- before this write. A death, revival or level cap in the same tick must
 -- not change the ordering. The recorded cursor is specific to each kill.
 OR CASE WHEN s.pets=0 THEN false ELSE EXISTS (
   SELECT 1 FROM (
     SELECT x.value::numeric award,p.pet,
       row_number() OVER (ORDER BY (p.pet->>'slot')::int,x.key)-1 AS seat,
       count(*) OVER (PARTITION BY (p.pet->>'slot')::int) AS occupants
     FROM jsonb_each_text(s.pet_xp) x
     LEFT JOIN LATERAL (
       SELECT l.current_state pet FROM pet_ledger l
       WHERE l.character_id=s.character_id AND l.pet_id=x.key AND l.version<s.version
       ORDER BY l.version DESC LIMIT 1
     ) p ON true
   ) a
   WHERE a.pet->>'place' IS DISTINCT FROM 'team' OR a.occupants<>1
      OR coalesce((a.pet->>'slot')::int,-1) NOT BETWEEN 0 AND 2
      OR coalesce((a.pet->>'hp')::int,0)<=0 OR coalesce((a.pet->>'level')::int,0) NOT BETWEEN 1 AND 199
      OR a.award IS DISTINCT FROM div(s.px,s.pets)
         +(((a.seat+s.pets-s.pet_cursor%s.pets)%s.pets)<mod(s.px,s.pets))::int
 ) END
-- check dropped
SELECT count(*) FROM settlement_drops d JOIN kill_settlements s ON s.kill_id=d.kill_id AND s.character_id=d.owner_id
 LEFT JOIN pickups p ON p.drop_id=d.drop_id LEFT JOIN ground_drops g ON g.id=d.drop_id
WHERE p.drop_id IS NOT NULL AND (g.id IS NOT NULL OR (p.kill_id,p.kind,p.qty)<>(d.kill_id,d.kind,d.qty) OR p.picked_at<s.settled_at OR p.picked_at>=d.expires OR p.picked_at<d.protected_until AND p.picked_by<>d.owner_id)
 OR g.id IS NOT NULL AND (g.kill_id,g.kind,g.qty,g.owner_id,g.zone,g.x,g.y,g.protected_until,g.expires)<>(d.kill_id,d.kind,d.qty,d.owner_id,d.zone,d.x,d.y,d.protected_until,d.expires)
-- check protected_material
SELECT count(*) FROM pickups p JOIN settlement_drops d USING(drop_id)
WHERE d.protected_until=d.expires AND p.kind IN (376,5400,5401,5402,5403,5405,5406,5407,5414,5415,5416)
 AND p.qty<>(SELECT coalesce(sum((current_state->>'qty')::int-coalesce((prior->>'qty')::int,0)),0) FROM item_ledger i
 WHERE (i.character_id,i.version)=(p.picked_by,p.version) AND (current_state->>'kind')::int=p.kind AND current_state @> '{"bound":true}')
-- check instance_chain
SELECT count(*) FROM chain h LEFT JOIN binding_openings b USING(character_id) WHERE
 (NOT coalesce(h.prior ? 'trade_id',false) AND h.prior IS DISTINCT FROM CASE WHEN h.pv<=b.version AND h.version>b.version THEN h.prev||'{"bound":true}'::jsonb ELSE h.prev END)
 OR h.prior ? 'trade_id' AND (h.prev IS NOT NULL OR NOT EXISTS (SELECT 1 FROM trade_moves m WHERE m.trade_id=h.prior->>'trade_id' AND m.recipient=h.character_id AND m.category=h.cat AND m.destination_id=h.id))
 OR h.prior->>'id'<>id OR obj->>'id'<>id OR h.prior->>'kind'<>obj->>'kind'
 OR obj IS NOT NULL AND h.prior @> '{"bound":true}' AND NOT obj @> '{"bound":true}'
 OR cat='pet' AND h.prior IS NOT NULL AND obj IS NOT NULL AND coalesce(h.prior->>'iv','0')<>coalesce(obj->>'iv','0')
-- check instance_terminal
SELECT count(*) FROM last_state h FULL JOIN live l USING(character_id,cat,id) WHERE h.obj IS DISTINCT FROM l.obj
-- check duplicate_instances
SELECT count(*) FROM (SELECT cat,id FROM live GROUP BY 1,2 HAVING count(*)>1 UNION ALL SELECT cat,id FROM hist WHERE prior IS NULL GROUP BY 1,2 HAVING count(*)>1) t
-- check instance_limits
SELECT count(*) FROM hist WHERE obj IS NOT NULL AND (coalesce((obj->>'iv')::int,0) NOT BETWEEN -8 AND 8 OR
 coalesce((obj->>'upgrade')::int,0) NOT BETWEEN 0 AND 10 OR coalesce((obj->>'misses')::int,0) NOT BETWEEN 0 AND
 CASE WHEN (obj->>'upgrade')::int BETWEEN 7 AND 9 THEN 4 ELSE 0 END OR (obj->>'qty')::int<1)
-- check adventure
SELECT count(*) FROM ad JOIN assets USING(character_id) CROSS JOIN unnest(ARRAY['quests','skills','flags','material_miss']) k
WHERE prev IS NOT NULL AND coalesce(nullif(prev->k,'null'),'{}')<>coalesce(nullif(prior->k,'null'),'{}')
 OR nv IS NULL AND coalesce(nullif(current_state->k,'null'),'{}')<>coalesce(nullif(state->k,'null'),'{}')
-- check material_pity
SELECT count(*) FROM ad,jsonb_each_text(coalesce(nullif(current_state->'material_miss','null'),'{}')) WHERE value::int NOT BETWEEN 1 AND 4
-- check pet_progress
SELECT count(*) FROM pp JOIN assets USING(character_id)
WHERE coalesce(prev,'{}')<>pity_before OR coalesce(pm,0)<>mix_before OR mix_after NOT BETWEEN mix_before AND least(mix_before+1,10)
 OR nv IS NULL AND (state->'pity'<>pity_after OR (state->>'mix_skill')::int<>mix_after)
-- check core_pity
SELECT count(*) FROM pp CROSS JOIN LATERAL jsonb_each_text(pity_after) LEFT JOIN cores ON kind=key::int
 WHERE lim IS NULL OR value::int NOT BETWEEN 1 AND lim-1
-- check collection_chain
SELECT count(*) FROM books WHERE has_prev AND pv<>old OR nv IS NULL AND val<>actual OR k IN ('pet_dex','recipe_dex') AND NOT val @> old
-- check collection_rules
SELECT count(*) FROM books b CROSS JOIN LATERAL jsonb_each_text(b.val) x
 WHERE CASE WHEN k='mix_miss' THEN x.value::int NOT BETWEEN 1 AND 2 ELSE x.value<>'true' END
 OR k<>'pet_dex' AND NOT EXISTS (SELECT 1 FROM recipes r WHERE x.key=r.a::text||'+'||r.b::text)
 OR k='mix_bound' AND NOT EXISTS (SELECT 1 FROM books j WHERE (j.character_id,j.version)=(b.character_id,b.version) AND j.k='mix_miss' AND j.val ? x.key)
-- check trade_receipts
SELECT count(*) FROM trade_sides s LEFT JOIN ops o USING(character_id,version) LEFT JOIN gp_ledger g USING(character_id,version)
 LEFT JOIN trade_sides t ON t.trade_id=s.trade_id AND t.character_id<>s.character_id
WHERE (s.account,s.request_id) IS DISTINCT FROM (o.account,o.request_id) OR t.gp IS NULL OR t.gp-s.gp<>coalesce(g.delta,0)
 OR g.reason<>'trade' OR g.bound_before<>g.bound_after OR g.bank_delta<>0 OR s.gp>g.balance_before-g.bound_before
-- check trade_pairs
SELECT count(*) FROM trade_orders o WHERE (SELECT count(*) FROM trade_sides s WHERE s.trade_id=o.id)<>2 OR
 (SELECT count(DISTINCT s.character_id) FROM jsonb_array_elements(record->'sides') j JOIN trade_sides s ON s.character_id::text=j->>'character_id' AND s.trade_id=o.id AND s.gp=(j->>'gp')::bigint)<>2
 OR EXISTS (SELECT 1 FROM trade_orders b WHERE b.digest=o.digest AND b.id<>o.id)
-- check trade_assets
SELECT count(*) FROM moves WHERE orig IS NULL OR target IS NULL OR (orig->>'kind')::int<>kind OR (target->>'kind')::int<>kind
 OR orig @> '{"bound":true}' OR target @> '{"bound":true}' OR (orig-'slot'-'qty'-'id')<>(target-'slot'-'qty'-'id')
 OR source_id=destination_id AND (remain IS NOT NULL OR received->>'trade_id' IS DISTINCT FROM trade_id OR received->>'transfer_from' IS DISTINCT FROM sender::text)
 OR source_id<>destination_id AND (remain IS NULL OR received IS NOT NULL OR orig-'qty'<>remain-'qty')
 OR category='pet' AND (orig->>'place'<>'pocket' OR orig#>>'{gear,id}'<>'' OR qty<>1 OR source_id<>destination_id)
 OR category='item' AND (kind>=100000 OR kind IN (178,179,180,354,355,356,357,4417,4418,8624,8627,8630,8633,5905,5911,5912,5913,5914)
 OR orig->>'place'<>'bag' OR (target->>'qty')::int<>qty OR (orig->>'qty')::int-coalesce((remain->>'qty')::int,0)<>qty)
-- check trade_orphans
SELECT count(*) FROM hist h JOIN trade_sides s USING(character_id,version)
 WHERE NOT EXISTS (SELECT 1 FROM trade_moves m WHERE m.trade_id=s.trade_id AND m.category=h.cat AND
 ((m.sender=h.character_id AND m.source_id=h.id) OR (m.recipient=h.character_id AND m.destination_id=h.id)))
-- check paid_actions
SELECT count(*) FROM gp_ledger g JOIN ops o USING(character_id,version)
WHERE reason IN ('craft','enhance','pet_mix') AND (delta>=0 OR bank_delta<>0 OR position(('-'||(-delta)::text||' GP') in result)=0
 OR bound_after<>CASE WHEN bound_before>balance_after THEN greatest(0,bound_before+delta) ELSE bound_before END)
-- check paid_orphans
SELECT count(*) FROM ops o LEFT JOIN gp_ledger g USING(character_id,version)
WHERE (result LIKE '合成成功%' OR result LIKE '合成失败%') AND reason IS DISTINCT FROM 'pet_mix'
 OR (result LIKE '% · 强化成功%' OR result LIKE '% · 强化失败%') AND reason IS DISTINCT FROM 'enhance'
 OR result LIKE '% · 制作成功%' AND reason IS DISTINCT FROM 'craft'
-- check work_materials
SELECT count(*) FROM work w WHERE NOT EXISTS (SELECT 1 FROM materials m WHERE (m.character_id,m.version)=(w.character_id,w.version))
 OR EXISTS (SELECT 1 FROM materials m WHERE (m.character_id,m.version)=(w.character_id,w.version) AND (bad OR qty<=0))
 OR (SELECT count(*) FROM work b WHERE (b.character_id,b.version)=(w.character_id,w.version))<>1
-- check crafting
SELECT count(*) FROM work w WHERE reason='craft' AND (obj IS NULL OR prior IS NOT NULL OR result NOT LIKE '%制作成功%' OR upgraded<>0 OR missed<>0 OR obj->>'place'<>'bag'
 OR funded<>(obj @> '{"bound":true}') OR NOT EXISTS (SELECT 1 FROM craft c WHERE c.kind=w.kind AND c.fee=w.fee)
 OR (SELECT jsonb_object_agg(mat::text,qty) FROM craft c WHERE c.kind=w.kind) IS DISTINCT FROM
 (SELECT jsonb_object_agg(kind::text,qty) FROM materials m WHERE (m.character_id,m.version)=(w.character_id,w.version)))
-- check enhancement
SELECT count(*) FROM work w WHERE reason='enhance' AND (
 (obj IS NULL AND (result NOT LIKE '%强化失败%' OR result !~ '维持 [+][3-6]([^0-9]|$)'))
 OR (obj IS NOT NULL AND (prior IS NULL OR obj->>'place'<>'bag' OR (funded OR prior @> '{"bound":true}' OR kind IN (5905,5911,5912,5913,5914))<>(obj @> '{"bound":true}')
 OR NOT CASE WHEN result LIKE '%强化成功%' THEN upgraded=u+1 AND missed=0 WHEN result LIKE '%强化失败%' THEN u>=3 AND upgraded=u AND m<4 AND missed=CASE WHEN u>=7 THEN m+1 ELSE 0 END ELSE false END))
 OR NOT EXISTS (SELECT 1 FROM enhance e JOIN materials m ON m.kind=e.mat AND m.character_id=w.character_id AND m.version=w.version
 WHERE (w.kind IS NULL OR e.kind=w.kind) AND w.fee=e.unit*(coalesce((w.prior->>'upgrade')::int,substring(w.result from '维持 [+]([3-6])')::int,0)+1)
 AND m.qty=e.qty+coalesce((w.prior->>'upgrade')::int,substring(w.result from '维持 [+]([3-6])')::int,0)/3)
 OR (SELECT count(*) FROM materials m WHERE (m.character_id,m.version)=(w.character_id,w.version))<>1)
-- check mix_outcome
SELECT count(*) FROM mix m WHERE NOT (result LIKE '合成成功%' AND (gone,born,changes)=(2,1,3) OR result LIKE '合成失败%' AND changes=0)
-- check mix_parents
SELECT count(*) FROM mix m WHERE born=1 AND NOT EXISTS (
 SELECT 1 FROM pet_ledger x JOIN pet_ledger y USING(character_id,version) JOIN pet_ledger z USING(character_id,version)
 JOIN recipes r ON (r.a,r.b,r.c)=((x.prior->>'kind')::int,(y.prior->>'kind')::int,(z.current_state->>'kind')::int)
 LEFT JOIN books b ON (b.character_id,b.version)=(x.character_id,x.version) AND b.k='mix_bound'
 WHERE (x.character_id,x.version)=(m.character_id,m.version) AND x.pet_id<>y.pet_id AND x.current_state IS NULL AND y.current_state IS NULL AND z.prior IS NULL
 AND x.prior->>'slot'=z.current_state->>'slot' AND x.prior->>'place'='pocket' AND y.prior->>'place'='pocket'
 AND (x.prior->>'hp')::int>0 AND (y.prior->>'hp')::int>0 AND z.current_state->>'place'='pocket' AND (z.current_state->>'xp')::int=0
 AND (x.prior->>'level')::int>=(SELECT lv FROM levels WHERE kind=r.a)+2*r.ga
 AND (y.prior->>'level')::int>=(SELECT lv FROM levels WHERE kind=r.b)+2*r.gb
 AND (z.current_state->>'level')::int=greatest((SELECT lv FROM levels WHERE kind=r.c),((x.prior->>'level')::int+(y.prior->>'level')::int)/2)
 AND (z.current_state->>'bonus')::int=least(12,1+((x.prior->>'bonus')::int+(y.prior->>'bonus')::int)/2)
 AND (z.current_state @> '{"bound":true}')=(m.funded OR x.prior @> '{"bound":true}' OR y.prior @> '{"bound":true}' OR coalesce(b.old ? (r.a::text||'+'||r.b::text),false)))
-- check mix_pity
SELECT count(*) FROM books b LEFT JOIN mix m USING(character_id,version)
 WHERE k='mix_miss' AND old<>val AND (m.result IS NULL OR NOT CASE WHEN m.born=0 THEN
 (SELECT count(*) FROM jsonb_each_text(val) x WHERE (old-x.key)=(val-x.key) AND x.value::int=coalesce((old->>x.key)::int,0)+1
 AND (NOT m.funded OR EXISTS (SELECT 1 FROM books j WHERE (j.character_id,j.version)=(b.character_id,b.version) AND j.k='mix_bound' AND j.val ? x.key)))=1
 ELSE (SELECT count(*) FROM jsonb_object_keys(old) x WHERE old-x=val)=1 END)
-- check quest_claim
SELECT count(*) FROM (SELECT character_id,key::int qid,value::int stage FROM assets,jsonb_each_text(state->'quests')) t
 LEFT JOIN quests q ON q.id=t.qid LEFT JOIN reward_grants g ON t.character_id=g.character_id AND g.reward='quest:'||t.qid
 WHERE q.id IS NULL OR stage NOT IN (0,1,2) OR stage=2 AND g.reward IS NULL OR q.repeating=0 AND stage<2 AND g.reward IS NOT NULL
-- check bank_funding
SELECT count(*) FROM cash WHERE bound_before IS NOT NULL AND (
 (bank_delta<>0)<>(reason IN ('bank_in','bank_out')) OR
 reason='bank_in' AND (delta>=0 OR bound_before-bound_after<>least(bound_before,-delta)) OR
 reason='bank_out' AND (delta<=0 OR bound_after-bound_before<>least(bound_bank_before,delta)) OR
 reason='grant' AND (delta<>1000 OR bound_after-bound_before<>delta) OR
 reason='buy' AND (delta>=0 OR bound_after<>CASE WHEN bound_before>balance_after THEN greatest(0,bound_before+delta) ELSE bound_before END))
-- check core_pickup
SELECT count(*) FROM pickups p WHERE p.kind>=100000 AND (qty<>1 OR
 (SELECT count(*) FROM pet_ledger l WHERE (l.character_id,l.version)=(p.picked_by,p.version) AND l.prior IS NULL
 AND (l.current_state->>'kind')::int=p.kind-100000 AND l.current_state->>'place'='pocket' AND (l.current_state->>'hp')::int=0)<>1)
-- check orphan_upgrades
SELECT count(*) FROM item_ledger i LEFT JOIN gp_ledger g USING(character_id,version)
 WHERE current_state IS NOT NULL AND ((prior->'upgrade',prior->'misses') IS DISTINCT FROM (current_state->'upgrade',current_state->'misses'))
 AND g.reason IS DISTINCT FROM 'enhance'
-- check lost_binding
SELECT count(*) FROM books b JOIN books m USING(character_id,version) CROSS JOIN LATERAL jsonb_object_keys(b.old) x
 WHERE b.k='mix_bound' AND m.k='mix_miss' AND m.val ? x AND NOT b.val ? x
-- check missing_progress
SELECT count(*) FROM assets a WHERE ((state->'pity'<>'{}' OR (state->>'mix_skill')::int>0)
 AND NOT EXISTS (SELECT 1 FROM pp WHERE pp.character_id=a.character_id)) OR
 (state ?| ARRAY['pet_dex','recipe_dex','mix_miss','mix_bound'] AND NOT EXISTS (SELECT 1 FROM dex WHERE dex.character_id=a.character_id))
-- stat characters
SELECT count(*) FROM assets
-- stat operations
SELECT count(*) FROM ops
-- stat grants
SELECT count(*) FROM reward_grants
-- stat trade
SELECT count(*) FROM trade_orders
-- stat traded_pets
SELECT count(*) FROM moves WHERE category='pet'
-- stat traded_items
SELECT count(*) FROM moves WHERE category='item'
-- stat gp_in
SELECT coalesce(sum(delta),0) FROM cash WHERE delta>0
-- stat gp_out
SELECT coalesce(-sum(delta),0) FROM cash WHERE delta<0
-- stat combat_gp
SELECT coalesce(sum(earned),0) FROM earn
-- stat revival
SELECT count(*) FROM revival_ledger
-- stat simultaneous
SELECT count(*) FROM combat WHERE fee IS NOT NULL AND earned>0
-- stat revival_gp
SELECT coalesce(sum(fee),0) FROM revival_ledger
-- stat kills
SELECT count(DISTINCT kill_id) FROM shares
-- stat historical_kills_without_split
SELECT count(*) FROM kill_rewards k LEFT JOIN shares s USING(kill_id) WHERE s.kill_id IS NULL
-- stat party
SELECT count(DISTINCT kill_id) FROM shares WHERE n>1
-- stat forfeit_gp
SELECT coalesce(sum(forfeit_gp),0) FROM shares
-- stat hero_xp
SELECT coalesce(sum(hero_xp-forfeit_xp),0) FROM shares
-- stat pet_xp
SELECT coalesce(sum(px),0) FROM shares
-- stat pickups
SELECT count(*) FROM pickups
-- stat core_pickups
SELECT count(*) FROM pickups WHERE kind>=100000
-- stat pity
SELECT count(*) FROM pp WHERE pity_before<>pity_after
-- stat collection
SELECT count(*) FROM dex
-- stat craft
SELECT count(*) FROM work WHERE reason='craft'
-- stat enhance_success
SELECT count(*) FROM work WHERE result LIKE '%强化成功%'
-- stat enhance_failure
SELECT count(*) FROM work WHERE result LIKE '%强化失败%'
-- stat enhance_without_delta
SELECT count(*) FROM work WHERE obj IS NULL
-- stat enhance_pity
SELECT count(*) FROM work WHERE m=4 AND upgraded=u+1
-- stat mix_success
SELECT count(*) FROM mix WHERE born=1
-- stat mix_failure
SELECT count(*) FROM mix WHERE born=0
-- stat mix_without_history
SELECT count(*) FROM mix m LEFT JOIN dex USING(character_id,version) WHERE born=0 AND dex.character_id IS NULL
-- stat workshop_gp
SELECT coalesce(sum(fee),0) FROM work
-- stat mix_gp
SELECT coalesce(-sum(delta),0) FROM mix
-- stat eligible_1
SELECT count(*) FROM shares WHERE n>1 AND pos=1
-- stat eligible_2
SELECT count(*) FROM shares WHERE n>1 AND pos=2
-- stat eligible_3
SELECT count(*) FROM shares WHERE n>1 AND pos=3
-- stat eligible_4
SELECT count(*) FROM shares WHERE n>1 AND pos=4
-- stat eligible_5
SELECT count(*) FROM shares WHERE n>1 AND pos=5
-- stat eligible_6
SELECT count(*) FROM shares WHERE n>1 AND pos=6
