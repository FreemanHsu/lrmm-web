ALTER TABLE receipts DROP CONSTRAINT receipts_kind_check,
    ADD CHECK (kind IN ('create','select','cancel','logout','game')),
    ADD CHECK (kind <> 'game' OR character_id IS NOT NULL),
    ADD COLUMN result text NOT NULL DEFAULT '';
CREATE UNIQUE INDEX game_version ON receipts(character_id,version) WHERE kind='game';

-- S1/S2 characters have the same empty inventory as a newly created one.
CREATE TABLE character_assets (
    character_id bigint PRIMARY KEY REFERENCES characters,
    state jsonb NOT NULL DEFAULT '{"version":0,"points":0,"auto":false,"bag":[],"grants":{}}',
    CHECK (state ?& ARRAY['version','points','bag','grants']),
    CHECK ((state->>'version')::bigint BETWEEN 0 AND 9007199254740991),
    CHECK ((state->>'points')::integer >= 0),
    CHECK (jsonb_array_length(state->'bag') <= 80),
    CHECK (jsonb_typeof(state->'grants') = 'object')
);
INSERT INTO character_assets(character_id) SELECT id FROM characters;

CREATE TABLE reward_grants (
    character_id bigint REFERENCES characters,
    reward text CHECK (reward <> ''),
    version bigint NOT NULL,
    PRIMARY KEY (character_id,reward)
);

-- A transfer between the player's wallet and the game source/sink. Both
-- sides derive from the same integer balances and cannot drift apart.
CREATE TABLE gp_ledger (
    character_id bigint REFERENCES characters,
    version bigint,
    reason text NOT NULL CHECK (reason <> ''),
    balance_before bigint NOT NULL CHECK (balance_before BETWEEN 0 AND 4294967295),
    balance_after bigint NOT NULL CHECK (balance_after BETWEEN 0 AND 4294967295),
    delta bigint GENERATED ALWAYS AS (balance_after - balance_before) STORED,
    counterpart bigint GENERATED ALWAYS AS (balance_before - balance_after) STORED,
    CHECK (balance_before <> balance_after),
    PRIMARY KEY (character_id,version)
);

CREATE TABLE kill_rewards (
    kill_id text PRIMARY KEY CHECK (kill_id <> ''),
    character_id bigint NOT NULL REFERENCES characters,
    version bigint NOT NULL
);
CREATE TABLE ground_drops (
    id text PRIMARY KEY CHECK (id <> ''),
    kill_id text NOT NULL REFERENCES kill_rewards,
    kind integer NOT NULL CHECK (kind > 0),
    qty integer NOT NULL CHECK (qty > 0),
    owner_id bigint NOT NULL REFERENCES characters,
    zone text NOT NULL CHECK (zone ~ '^[0-9]{3}$'),
    x smallint NOT NULL CHECK (x BETWEEN 0 AND 255),
    y smallint NOT NULL CHECK (y BETWEEN 0 AND 255),
    protected_until bigint NOT NULL,
    expires bigint NOT NULL CHECK (expires > protected_until)
);
CREATE INDEX drops_by_expiry ON ground_drops(expires);
CREATE TABLE pickups (
    drop_id text PRIMARY KEY,
    kill_id text NOT NULL REFERENCES kill_rewards,
    kind integer NOT NULL,
    qty integer NOT NULL,
    picked_by bigint NOT NULL REFERENCES characters,
    version bigint NOT NULL,
    picked_at bigint NOT NULL
);
