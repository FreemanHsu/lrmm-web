-- The ordinary GP ledger stores net changes. Preserve the separate fee
-- even when a killing blow earned GP during the same 50ms world step.
CREATE TABLE revival_ledger (
 character_id bigint REFERENCES characters,
 version bigint NOT NULL CHECK(version>0),
 fee integer NOT NULL CHECK (fee BETWEEN 0 AND 1000),
 wallet_before bigint NOT NULL CHECK(wallet_before BETWEEN 0 AND 4294967295),
 wallet_after bigint NOT NULL CHECK(wallet_after>=0),
 PRIMARY KEY(character_id,version),
 CHECK(wallet_after+fee=wallet_before AND wallet_after>=fee)
);
ALTER TABLE character_assets ADD CONSTRAINT material_counter_type CHECK (
 NOT (state ? 'material_miss') OR jsonb_typeof(state->'material_miss')='object'
);
