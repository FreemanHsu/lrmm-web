ALTER TABLE character_assets
    ALTER COLUMN state SET DEFAULT '{"version":0,"points":0,"auto":false,"bag":[],"grants":{},"gear":{},"vault":[],"bank":"0"}';
UPDATE character_assets SET state=state || '{"gear":{},"vault":[],"bank":"0"}'::jsonb;
ALTER TABLE character_assets
    ADD CHECK (state ?& ARRAY['gear','vault','bank']),
    ADD CHECK (jsonb_typeof(state->'gear')='object' AND jsonb_array_length(state->'vault') <= 80),
    ADD CHECK (jsonb_typeof(state->'bank')='string' AND state->>'bank' ~ '^(0|[1-9][0-9]{0,9})$'
               AND (state->>'bank')::bigint BETWEEN 0 AND 4294967295);

-- Bank movements are pure transfers. The existing wallet counterpart is
-- the bank for these entries and the game source/sink otherwise.
ALTER TABLE gp_ledger
    ADD COLUMN bank_before bigint NOT NULL DEFAULT 0 CHECK (bank_before BETWEEN 0 AND 4294967295),
    ADD COLUMN bank_after bigint NOT NULL DEFAULT 0 CHECK (bank_after BETWEEN 0 AND 4294967295),
    ADD COLUMN bank_delta bigint GENERATED ALWAYS AS (bank_after - bank_before) STORED,
    ADD CHECK (bank_before=bank_after OR bank_after-bank_before=balance_before-balance_after);

CREATE TABLE item_ledger (
    character_id bigint REFERENCES characters,
    version bigint,
    item_id text COLLATE "C" CHECK (item_id <> ''),
    prior jsonb,
    current_state jsonb,
    opening boolean NOT NULL DEFAULT false,
    PRIMARY KEY (character_id,version,item_id),
    CHECK (prior IS DISTINCT FROM current_state)
);
-- Even retired instances can never be created again, including by a
-- different character. A move changes the existing instance in one row.
CREATE UNIQUE INDEX item_origin ON item_ledger(item_id) WHERE prior IS NULL;
INSERT INTO item_ledger(character_id,version,item_id,current_state,opening)
SELECT character_id,(state->>'version')::bigint,item->>'id',item || '{"place":"bag"}'::jsonb,true
FROM character_assets CROSS JOIN LATERAL jsonb_array_elements(state->'bag') AS item;
