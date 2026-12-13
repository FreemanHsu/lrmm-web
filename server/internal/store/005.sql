ALTER TABLE character_assets
    ALTER COLUMN state SET DEFAULT '{"version":0,"points":0,"auto":false,"bag":[],"grants":{},"gear":{},"vault":[],"bank":"0","pets":[],"pity":{},"mix_skill":0}';
UPDATE character_assets SET state=state || '{"pets":[],"pity":{},"mix_skill":0}'::jsonb;
ALTER TABLE character_assets
    ADD CHECK (state ?& ARRAY['pets','pity','mix_skill']),
    ADD CHECK (jsonb_array_length(state->'pets') <= 103 AND jsonb_typeof(state->'pity')='object'),
    ADD CHECK (jsonb_typeof(state->'mix_skill')='number' AND (state->>'mix_skill')::bigint >= 0);

CREATE TABLE pet_ledger (
    character_id bigint REFERENCES characters,
    version bigint,
    pet_id text COLLATE "C" CHECK (pet_id <> ''),
    prior jsonb,
    current_state jsonb,
    PRIMARY KEY (character_id,version,pet_id),
    CHECK (prior IS DISTINCT FROM current_state),
    CHECK (prior->>'id'=pet_id AND current_state->>'id'=pet_id),
    CHECK (prior->>'kind'=current_state->>'kind')
);
-- Creation rows survive consumption. A retired ID cannot change owner or return.
CREATE UNIQUE INDEX pet_origin ON pet_ledger(pet_id) WHERE prior IS NULL;

CREATE TABLE pet_progress_ledger (
    character_id bigint REFERENCES characters,
    version bigint,
    pity_before jsonb NOT NULL,
    pity_after jsonb NOT NULL,
    mix_before bigint NOT NULL CHECK (mix_before >= 0),
    mix_after bigint NOT NULL CHECK (mix_after >= 0),
    PRIMARY KEY (character_id,version),
    CHECK (pity_before <> pity_after OR mix_before <> mix_after)
);
