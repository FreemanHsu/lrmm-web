-- One row per unordered pair. Only the recipient can accept a pending link.
CREATE TABLE social_links (
    requester bigint NOT NULL REFERENCES characters,
    recipient bigint NOT NULL REFERENCES characters,
    accepted boolean NOT NULL DEFAULT false,
    CHECK (requester <> recipient)
);
CREATE UNIQUE INDEX social_pair ON social_links(least(requester,recipient),greatest(requester,recipient));
CREATE INDEX social_requested ON social_links(requester);
CREATE INDEX social_received ON social_links(recipient);

CREATE TABLE social_blocks (
    owner bigint NOT NULL REFERENCES characters,
    target bigint NOT NULL REFERENCES characters,
    PRIMARY KEY (owner,target),
    CHECK (owner <> target)
);

CREATE TABLE social_settings (
    actor bigint PRIMARY KEY REFERENCES characters,
    deny_strangers boolean NOT NULL DEFAULT false,
    cleared bigint NOT NULL DEFAULT 0 CHECK (cleared >= 0)
);

-- Keep digests, never plaintext, for idempotency beyond message expiry.
CREATE TABLE social_receipts (
    actor bigint NOT NULL REFERENCES characters,
    request_id text COLLATE "C" NOT NULL CHECK (request_id ~ '^[A-Za-z0-9_-]{1,80}$'),
    digest bytea NOT NULL CHECK (octet_length(digest)=32),
    sent boolean NOT NULL,
    created_at timestamptz NOT NULL,
    PRIMARY KEY (actor,request_id)
);
CREATE INDEX social_rate ON social_receipts(actor,sent,created_at);

CREATE TABLE social_messages (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel text NOT NULL CHECK (channel IN ('private','nearby','world','team','guild','announcement')),
    sender bigint REFERENCES characters,
    recipient bigint REFERENCES characters,
    group_id text NOT NULL DEFAULT '',
    body text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 200),
    created_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL CHECK (expires_at > created_at),
    CHECK ((channel='announcement') = (sender IS NULL)),
    CHECK ((channel='private') = (recipient IS NOT NULL)),
    CHECK ((channel IN ('team','guild')) = (group_id <> '')),
    CHECK (sender <> recipient)
);
CREATE INDEX social_expiry ON social_messages(expires_at);
CREATE INDEX social_public ON social_messages(id) WHERE channel IN ('world','announcement');

-- Membership is an opaque per-character admission nonce, never a shared group ID.
CREATE TABLE social_audience (
    message_id bigint NOT NULL REFERENCES social_messages ON DELETE CASCADE,
    actor bigint NOT NULL REFERENCES characters,
    membership text NOT NULL DEFAULT '',
    PRIMARY KEY (message_id,actor)
);
CREATE INDEX social_inbox ON social_audience(actor,message_id DESC);
