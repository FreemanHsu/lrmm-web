-- Keep account creation compatible with accounts VALUES($1,$2). Lease and
-- disable updates contend on the same row, including during a login race.
ALTER TABLE login_leases ADD COLUMN disabled boolean NOT NULL DEFAULT false,
    ADD CHECK (NOT disabled OR expires_at IS NULL);

-- Preserve the exact validated JSON bytes used to compute each digest.
CREATE TABLE rule_revisions (
    version bigint PRIMARY KEY CHECK (version > 0),
    data text NOT NULL CHECK (json_typeof(data::json)='object'),
    digest text NOT NULL CHECK (digest=encode(sha256(convert_to(data,'UTF8')),'hex')),
    author text NOT NULL,
    at_ms bigint NOT NULL
);
CREATE TABLE operator_audit (
    sequence_no bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    operator_name text COLLATE "C" NOT NULL,
    request_id text COLLATE "C" NOT NULL,
    role_name text NOT NULL CHECK (role_name IN ('operator','maintainer')),
    action text NOT NULL CHECK (action IN ('create','disable','enable','announce','publish','rollback','backup','restore')),
    account text NOT NULL,
    version bigint NOT NULL CHECK (version >= 0),
    at_ms bigint NOT NULL,
    status text NOT NULL,
    CHECK (CASE WHEN action IN ('backup','restore') THEN status IN ('success','failure') ELSE status='' END),
    UNIQUE (operator_name,request_id)
);
-- Excludes all credentials, even their digests. A salted password hash may
-- differ legitimately on retries. A replay never overwrites the account.
CREATE TABLE operator_requests (
    operator_name text COLLATE "C" NOT NULL,
    request_id text COLLATE "C" NOT NULL,
    fingerprint bytea NOT NULL CHECK (octet_length(fingerprint)=32),
    PRIMARY KEY (operator_name,request_id),
    FOREIGN KEY (operator_name,request_id) REFERENCES operator_audit(operator_name,request_id)
);
