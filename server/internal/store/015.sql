-- Old pet IVs and equipment upgrades default to the neutral value zero.
-- No rewrite of old instances or historical ledger rows is needed.
ALTER TABLE character_assets ADD CONSTRAINT collection_types CHECK (
  (NOT state ? 'pet_dex' OR jsonb_typeof(state->'pet_dex')='object')
  AND (NOT state ? 'recipe_dex' OR jsonb_typeof(state->'recipe_dex')='object')
  AND (NOT state ? 'mix_miss' OR jsonb_typeof(state->'mix_miss')='object')
  AND (NOT state ? 'mix_bound' OR jsonb_typeof(state->'mix_bound')='object')
  AND (state->'gear') - ARRAY['weapon','armor','gloves','boots','helmet','necklace','bracelet','ring']::text[] = '{}'::jsonb
);
CREATE TABLE collection_ledger (
  character_id bigint REFERENCES characters,
  version bigint CHECK (version>0),
  prior jsonb NOT NULL,
  current_state jsonb NOT NULL,
  CHECK (prior IS DISTINCT FROM current_state),
  PRIMARY KEY(character_id,version)
);
