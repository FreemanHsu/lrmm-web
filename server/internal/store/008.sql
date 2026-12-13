-- Equal timestamps reserve personal drops exclusively until expiry.
ALTER TABLE ground_drops DROP CONSTRAINT ground_drops_check,
 ADD CONSTRAINT ground_drops_expiry CHECK (expires >= protected_until);

-- kill_rewards remains the exactly-once fence for both legacy and party
-- kills. Each row below captures one participant's share at the death tick.
CREATE TABLE kill_settlements (
    kill_id text NOT NULL REFERENCES kill_rewards,
    character_id bigint NOT NULL REFERENCES characters,
    version bigint NOT NULL CHECK (version > 0),
    ordinal integer NOT NULL CHECK (ordinal >= 0),
    settled_at bigint NOT NULL,
    species integer NOT NULL CHECK (species > 0),
    team_id text NOT NULL,
    team_version bigint NOT NULL CHECK (team_version >= 0),
    mode text NOT NULL CHECK (mode IN ('round','random')),
    members text[] NOT NULL CHECK (cardinality(members) BETWEEN 1 AND 6),
    share_cursor bigint NOT NULL CHECK (share_cursor >= 0),
    pet_cursor bigint NOT NULL CHECK (pet_cursor >= 0),
    base_xp bigint NOT NULL CHECK (base_xp >= 0),
    base_gp bigint NOT NULL CHECK (base_gp >= 0),
    hero_xp bigint NOT NULL CHECK (hero_xp >= 0),
    pet_xp jsonb NOT NULL CHECK (jsonb_typeof(pet_xp)='object'),
    gp bigint NOT NULL CHECK (gp >= 0),
    forfeit_gp bigint NOT NULL CHECK (forfeit_gp=0 OR forfeit_gp=gp),
    PRIMARY KEY (kill_id,character_id),
    UNIQUE (character_id,version,ordinal),
    CHECK (character_id::text = ANY(members)),
    CHECK ((team_id='' AND team_version=0 AND cardinality(members)=1 AND mode='round')
        OR (team_id<>'' AND team_version>0))
);

-- Pickup removes ground_drops. Keep original ownership independent of any
-- later pickup after the protection window, expiry or inventory changes.
CREATE TABLE settlement_drops (
    drop_id text PRIMARY KEY CHECK (drop_id <> ''),
    kill_id text NOT NULL,
    owner_id bigint NOT NULL,
    kind integer NOT NULL CHECK (kind > 0),
    qty integer NOT NULL CHECK (qty > 0),
    zone text NOT NULL CHECK (zone ~ '^[0-9]{3}$'),
    x smallint NOT NULL CHECK (x BETWEEN 0 AND 255),
    y smallint NOT NULL CHECK (y BETWEEN 0 AND 255),
    protected_until bigint NOT NULL,
    expires bigint NOT NULL CHECK (expires >= protected_until),
    FOREIGN KEY (kill_id,owner_id) REFERENCES kill_settlements(kill_id,character_id)
);
CREATE INDEX settlement_by_kill ON settlement_drops(kill_id,owner_id);
