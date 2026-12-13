-- The old schema did not track funding sources. Preserve balances, versions,
-- quantities and IDs and record the exact pre-migration snapshot for audit.
CREATE TABLE binding_openings (
    character_id bigint PRIMARY KEY REFERENCES characters,
    version bigint NOT NULL,
    wallet bigint NOT NULL CHECK (wallet BETWEEN 0 AND 4294967295),
    prior jsonb NOT NULL
);
INSERT INTO binding_openings(character_id,version,wallet,prior)
SELECT a.character_id,(a.state->>'version')::bigint,g.gold,a.state
FROM character_assets a JOIN progress g USING(character_id);

UPDATE character_assets a SET state=a.state || jsonb_build_object(
    'bound_gold',b.wallet,'bound_bank',(a.state->>'bank')::bigint,
    'bag',coalesce((SELECT jsonb_agg(v||'{"bound":true}'::jsonb ORDER BY n)
        FROM jsonb_array_elements(a.state->'bag') WITH ORDINALITY t(v,n)),'[]'::jsonb),
    'vault',coalesce((SELECT jsonb_agg(v||'{"bound":true}'::jsonb ORDER BY n)
        FROM jsonb_array_elements(a.state->'vault') WITH ORDINALITY t(v,n)),'[]'::jsonb),
    'gear',coalesce((SELECT jsonb_object_agg(k,v||'{"bound":true}'::jsonb)
        FROM jsonb_each(a.state->'gear') t(k,v)),'{}'::jsonb),
    'pets',coalesce((SELECT jsonb_agg((CASE WHEN coalesce(v#>>'{gear,id}','')<>''
        THEN jsonb_set(v,'{gear,bound}','true'::jsonb) ELSE v END)||'{"bound":true}'::jsonb ORDER BY n)
        FROM jsonb_array_elements(a.state->'pets') WITH ORDINALITY t(v,n)),'[]'::jsonb))
FROM binding_openings b WHERE b.character_id=a.character_id;

ALTER TABLE character_assets ADD CHECK (
    coalesce((state->>'bound_gold')::bigint,0) BETWEEN 0 AND 4294967295
    AND coalesce((state->>'bound_bank')::bigint,0) BETWEEN 0 AND (state->>'bank')::bigint);
-- NULL marks pre-upgrade history. New writes supply all four amounts.
ALTER TABLE gp_ledger
    ADD COLUMN bound_before bigint,
    ADD COLUMN bound_after bigint,
    ADD COLUMN bound_bank_before bigint,
    ADD COLUMN bound_bank_after bigint,
    ADD CHECK (num_nonnulls(bound_before,bound_after,bound_bank_before,bound_bank_after) IN (0,4)
        AND bound_before BETWEEN 0 AND balance_before AND bound_after BETWEEN 0 AND balance_after
        AND bound_bank_before BETWEEN 0 AND bank_before AND bound_bank_after BETWEEN 0 AND bank_after
        AND (bank_before=bank_after OR bound_before+bound_bank_before=bound_after+bound_bank_after));

CREATE TABLE trade_orders (
    id text COLLATE "C" PRIMARY KEY CHECK (id <> ''),
    revision bigint NOT NULL CHECK (revision>0),
    committed_at bigint NOT NULL,
    digest bytea NOT NULL CHECK (octet_length(digest)=32),
    record jsonb NOT NULL CHECK (jsonb_array_length(record->'sides')=2)
);
CREATE TABLE trade_sides (
    trade_id text COLLATE "C" NOT NULL REFERENCES trade_orders,
    character_id bigint NOT NULL REFERENCES characters,
    version bigint NOT NULL CHECK (version>0),
    account text COLLATE "C" NOT NULL,
    request_id text COLLATE "C" NOT NULL,
    gp bigint NOT NULL CHECK (gp BETWEEN 0 AND 4294967295),
    PRIMARY KEY (trade_id,character_id),
    UNIQUE (character_id,version),
    UNIQUE (account,request_id),
    FOREIGN KEY (account,request_id) REFERENCES receipts
);
CREATE TABLE trade_moves (
    trade_id text COLLATE "C" NOT NULL,
    category text NOT NULL CHECK (category IN ('item','pet')),
    source_id text COLLATE "C" NOT NULL,
    destination_id text COLLATE "C" NOT NULL,
    sender bigint NOT NULL,
    recipient bigint NOT NULL CHECK (recipient<>sender),
    kind integer NOT NULL CHECK (kind>0),
    qty integer NOT NULL CHECK (qty>0),
    PRIMARY KEY (trade_id,category,source_id),
    UNIQUE (trade_id,category,destination_id),
    FOREIGN KEY (trade_id,sender) REFERENCES trade_sides,
    FOREIGN KEY (trade_id,recipient) REFERENCES trade_sides,
    CHECK (category<>'pet' OR (qty=1 AND source_id=destination_id))
);
CREATE INDEX trade_items_by_id ON trade_moves(category,destination_id);
