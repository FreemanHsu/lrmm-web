-- Existing S1 characters keep their identity, spawn and entry layer.
ALTER TABLE positions ADD COLUMN position_revision bigint NOT NULL DEFAULT 0
    CHECK (position_revision >= 0);
ALTER TABLE positions ALTER COLUMN content_version SET DEFAULT 2;
UPDATE positions SET content_version=2 WHERE content_version=1;
