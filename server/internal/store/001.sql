CREATE TABLE accounts (
    account text COLLATE "C" PRIMARY KEY CHECK (account <> ''),
    password_hash bytea NOT NULL CHECK (octet_length(password_hash) > 0)
);

-- Keep the epoch counter even when the lease has been released.
CREATE TABLE login_leases (
    account text COLLATE "C" PRIMARY KEY REFERENCES accounts,
    epoch bigint NOT NULL DEFAULT 0 CHECK (epoch BETWEEN 0 AND 9007199254740991),
    expires_at timestamptz
);

CREATE TABLE characters (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account text COLLATE "C" NOT NULL REFERENCES accounts,
    slot smallint NOT NULL CHECK (slot BETWEEN 0 AND 2),
    name text NOT NULL CHECK (char_length(name) BETWEEN 2 AND 12),
    name_key text COLLATE "C" NOT NULL UNIQUE CHECK (name_key <> ''),
    hero_type smallint NOT NULL CHECK (hero_type BETWEEN 0 AND 3),
    head integer NOT NULL CHECK (head BETWEEN 0 AND 65535),
    revision bigint NOT NULL DEFAULT 1 CHECK (revision > 0),
    UNIQUE (account, slot),
    UNIQUE (account, id, slot)
);

CREATE TABLE progress (
    character_id bigint PRIMARY KEY REFERENCES characters,
    level integer NOT NULL DEFAULT 1 CHECK (level > 0),
    experience numeric(20,0) NOT NULL DEFAULT 0 CHECK (experience BETWEEN 0 AND 18446744073709551615),
    gold bigint NOT NULL DEFAULT 0 CHECK (gold BETWEEN 0 AND 4294967295),
    str integer NOT NULL CHECK (str >= 0),
    dex integer NOT NULL CHECK (dex >= 0),
    aim integer NOT NULL CHECK (aim >= 0),
    luck integer NOT NULL CHECK (luck >= 0),
    hp integer NOT NULL CHECK (hp >= 0),
    mp integer NOT NULL CHECK (mp >= 0)
);

CREATE TABLE positions (
    character_id bigint PRIMARY KEY REFERENCES characters,
    zone text NOT NULL DEFAULT '057' CHECK (zone ~ '^[0-9]{3}$'),
    x smallint NOT NULL DEFAULT 91 CHECK (x BETWEEN 0 AND 255),
    y smallint NOT NULL DEFAULT 110 CHECK (y BETWEEN 0 AND 255),
    entry_layer smallint NOT NULL DEFAULT 254 CHECK (entry_layer BETWEEN 0 AND 255),
    revive_zone text NOT NULL DEFAULT '057' CHECK (revive_zone ~ '^[0-9]{3}$'),
    content_version integer NOT NULL DEFAULT 1 CHECK (content_version > 0)
);

CREATE TABLE receipts (
    account text COLLATE "C" NOT NULL REFERENCES accounts,
    request_id text COLLATE "C" NOT NULL CHECK (request_id ~ '^[A-Za-z0-9_-]{1,80}$'),
    digest text NOT NULL CHECK (digest <> ''),
    kind text NOT NULL CHECK (kind IN ('create','select','cancel','logout')),
    epoch bigint NOT NULL CHECK (epoch > 0),
    version bigint NOT NULL CHECK (version >= 0),
    selection_id bigint NOT NULL CHECK (selection_id >= 0),
    character_id bigint,
    slot smallint NOT NULL,
    sequence_no bigint GENERATED ALWAYS AS IDENTITY,
    PRIMARY KEY (account, request_id),
    CHECK (kind NOT IN ('create','select') OR character_id IS NOT NULL),
    FOREIGN KEY (account, character_id, slot) REFERENCES characters (account, id, slot)
);
CREATE INDEX recent_receipts ON receipts(account, sequence_no DESC);
