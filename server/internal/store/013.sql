-- 011 used an unnamed CHECK on action and status. Resolve its catalog name,
-- without assuming how PostgreSQL chose to name a multi-column constraint.
DO $$
DECLARE old_check text;
BEGIN
    SELECT c.conname INTO STRICT old_check
    FROM pg_constraint c JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=ANY(c.conkey)
    WHERE c.conrelid='operator_audit'::regclass AND c.contype='c' AND a.attname='status';
    EXECUTE format('ALTER TABLE operator_audit DROP CONSTRAINT %I', old_check);
END $$;

-- A crash or an offline copy taken during backup retains a pending row.
-- Historical 011 operations do not have an output name or finish timestamp.
ALTER TABLE operator_audit
    ADD COLUMN archive text NOT NULL DEFAULT '',
    ADD COLUMN destination text NOT NULL DEFAULT '',
    ADD COLUMN finished_at bigint NOT NULL DEFAULT 0,
    ADD CONSTRAINT operator_archive_check CHECK (
        (archive='' OR archive ~ '^b-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}$')
        AND (destination='' OR (action='restore' AND destination ~ '^r[0-9a-f]{8}$'))
        AND CASE WHEN action IN ('backup','restore') THEN
            role_name='maintainer' AND account='' AND (
                (status='pending' AND finished_at=0 AND destination='' AND
                    ((action='backup' AND archive='') OR (action='restore' AND archive<>'')))
                OR (status IN ('success','failure') AND (finished_at=0 OR finished_at>=at_ms)))
        ELSE status='' AND archive='' AND destination='' AND finished_at=0 END
    );
