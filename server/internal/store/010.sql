-- A single leader pointer and a deferred membership FK enforce exactly one
-- leader at commit. Creation and disband can change both ends in one tx.
CREATE TABLE guilds (
    id text COLLATE "C" PRIMARY KEY CHECK (id <> ''),
    name text NOT NULL CHECK (char_length(name) BETWEEN 2 AND 12),
    name_key text COLLATE "C" NOT NULL UNIQUE CHECK (name_key <> ''),
    intro text NOT NULL DEFAULT '' CHECK (char_length(intro) <= 120),
    notice text NOT NULL DEFAULT '' CHECK (char_length(notice) <= 120),
    leader_id bigint NOT NULL REFERENCES characters,
    version bigint NOT NULL DEFAULT 1 CHECK (version > 0)
);
CREATE TABLE guild_members (
    actor bigint PRIMARY KEY REFERENCES characters,
    guild_id text COLLATE "C" NOT NULL REFERENCES guilds ON DELETE CASCADE,
    deputy boolean NOT NULL DEFAULT false,
    admission bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
    membership text COLLATE "C" NOT NULL UNIQUE DEFAULT gen_random_uuid()::text,
    UNIQUE (guild_id,actor)
);
ALTER TABLE guilds ADD CONSTRAINT guild_leader_member
    FOREIGN KEY (id,leader_id) REFERENCES guild_members(guild_id,actor)
    DEFERRABLE INITIALLY DEFERRED;

-- A pending row is one directional proposal, never accepted implicitly.
CREATE TABLE guild_pending (
    guild_id text COLLATE "C" NOT NULL REFERENCES guilds ON DELETE CASCADE,
    actor bigint NOT NULL REFERENCES characters,
    invited boolean NOT NULL,
    PRIMARY KEY (guild_id,actor)
);
CREATE INDEX guild_pending_actor ON guild_pending(actor);
-- Receipts outlive disband, preventing an old create/accept from being replayed.
CREATE TABLE guild_receipts (
    actor bigint NOT NULL REFERENCES characters,
    request_id text COLLATE "C" NOT NULL CHECK (request_id ~ '^[A-Za-z0-9_-]{1,80}$'),
    digest bytea NOT NULL CHECK (octet_length(digest)=32),
    created_at timestamptz NOT NULL,
    PRIMARY KEY (actor,request_id)
);
