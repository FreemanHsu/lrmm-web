-- hero_xp keeps the original share. Only the excess over the durable
-- unsigned 64-bit balance is uncredited. Never roll back unrelated deaths.
ALTER TABLE kill_settlements ADD COLUMN forfeit_xp bigint NOT NULL DEFAULT 0
    CHECK (forfeit_xp BETWEEN 0 AND hero_xp);
