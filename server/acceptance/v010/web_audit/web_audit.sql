WITH
directions(a,b) AS (VALUES @DIRECTIONS@),
expected(field,hash) AS (VALUES @FIELDS@),
who AS (
 SELECT c.id,a.state,
   jsonb_build_object('slot',c.slot,'type',c.hero_type,'head',c.head,'level',g.level,
     'experience',g.experience::text,'gold',g.gold::text,'map',p.zone,'cell',jsonb_build_array(p.x,p.y),
     'entry_layer',p.entry_layer,'content_version',p.content_version,
     'stats',jsonb_build_object('str',g.str,'dex',g.dex,'aim',g.aim,'luck',g.luck,'hp',g.hp,'mp',g.mp)) hero
 FROM public.characters c JOIN public.character_assets a ON a.character_id=c.id
 JOIN public.progress g ON g.character_id=c.id JOIN public.positions p ON p.character_id=c.id
 WHERE current_setting('transaction_read_only')='on'
 AND current_setting('transaction_isolation') IN ('repeatable read','serializable')
 AND encode(sha256(convert_to(to_jsonb(c.id::text)::text,'UTF8')),'hex')='@ACTOR@'
),
known AS (
 SELECT w.*,coalesce(state->'pet_dex','{}') ||
   coalesce((SELECT jsonb_object_agg(p->>'kind',true) FROM jsonb_array_elements(state->'pets') p),'{}') animals
 FROM who w
),
learned AS (
 SELECT k.*,coalesce(state->'recipe_dex','{}') ||
   coalesce((SELECT jsonb_object_agg(a::text||'+'||b::text,true) FROM directions
      WHERE (animals ? a::text AND animals ? b::text)
        OR (a=25 AND b=121 AND (state->>'mix_skill')::int>0)
        OR (a=193 AND b=177 AND state->'grants' @> '{"quest:2":true}')),'{}') recipes
 FROM known k
),
pocket AS (
 SELECT DISTINCT (x->>'kind')||'+'||(y->>'kind') AS pair
 FROM learned CROSS JOIN LATERAL jsonb_array_elements(state->'pets') x
 CROSS JOIN LATERAL jsonb_array_elements(state->'pets') y
 WHERE x->>'place'='pocket' AND y->>'place'='pocket' AND x->>'id'<>y->>'id'
 AND recipes ? ((x->>'kind')||'+'||(y->>'kind'))
),
projected AS (
 SELECT l.*,state || hero || jsonb_build_object(
   'bound_gold',coalesce(state->'bound_gold','0'),'bound_bank',coalesce(state->'bound_bank','0'),
   'pet_dex',animals,'recipe_dex',recipes,
   'mix_miss',coalesce((SELECT jsonb_object_agg(pair,coalesce(state->'mix_miss'->pair,'0')) FROM pocket),'{}'),
   'mix_bound',coalesce((SELECT jsonb_object_agg(pair,coalesce(state->'mix_bound'->pair,'false')) FROM pocket),'{}')
 ) view_state
 FROM learned l
),
records AS (
 SELECT c.*,lag(current_state) OVER (ORDER BY version) prev,lead(version) OVER (ORDER BY version) nv
 FROM public.collection_ledger c JOIN who ON who.id=c.character_id
),
keys(k) AS (VALUES ('pet_dex'),('recipe_dex'),('mix_miss'),('mix_bound')),
changes AS (
 SELECT k,version,nv,coalesce(nullif(prior->k,'null'),'{}') old,
   coalesce(nullif(current_state->k,'null'),'{}') val,coalesce(nullif(prev->k,'null'),'{}') earlier
 FROM records CROSS JOIN keys
)
SELECT jsonb_build_object(
 'errors',coalesce((SELECT jsonb_agg(field ORDER BY field) FROM expected
   WHERE encode(sha256(convert_to((view_state->field)::text,'UTF8')),'hex') IS DISTINCT FROM hash),'[]'),
 'collection',NOT EXISTS (SELECT 1 FROM changes WHERE old<>earlier
   OR version>(p.state->>'version')::bigint
   OR (nv IS NULL AND val<>coalesce(p.state->k,'{}'))
   OR (k IN ('pet_dex','recipe_dex') AND NOT val @> old))
   AND NOT EXISTS (SELECT 1 FROM keys WHERE coalesce(p.state->k,'{}')<>'{}' AND NOT EXISTS (SELECT 1 FROM records)),
 'saved',encode(sha256(convert_to(jsonb_build_array(p.state,p.hero,
    (SELECT coalesce(jsonb_agg(jsonb_build_array(version,prior,current_state) ORDER BY version),'[]') FROM records))::text,'UTF8')),'hex')
) FROM projected p
