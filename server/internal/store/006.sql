ALTER TABLE character_assets
    ALTER COLUMN state SET DEFAULT '{"version":0,"points":0,"auto":false,"bag":[],"grants":{},"gear":{},"vault":[],"bank":"0","pets":[],"pity":{},"mix_skill":0,"quests":{},"flags":{},"skills":{}}';
UPDATE character_assets SET state=state || '{"quests":{},"flags":{},"skills":{}}'::jsonb;
ALTER TABLE character_assets
    ADD CHECK (state ?& ARRAY['quests','flags','skills']),
    ADD CHECK (jsonb_typeof(state->'quests')='object' AND jsonb_typeof(state->'flags')='object'
               AND jsonb_typeof(state->'skills')='object');

-- A single durable journal for quest flags, skill purchases and travel.
-- The same (character_id,version) identifies grants, GP, item and pet changes.
CREATE TABLE adventure_ledger (
    character_id bigint REFERENCES characters,
    version bigint,
    reason text NOT NULL CHECK(reason<>''),
    prior jsonb NOT NULL,
    current_state jsonb NOT NULL,
    origin text NOT NULL,
    destination text NOT NULL,
    cell_x smallint NOT NULL,
    cell_y smallint NOT NULL,
    xp numeric(20,0) NOT NULL,
    PRIMARY KEY(character_id,version),
    CHECK (prior<>current_state OR origin<>destination)
);
