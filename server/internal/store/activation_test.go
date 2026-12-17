package store

import (
	"encoding/json"
	"testing"
)

// Inject an error on the last insert, after the revision and audit rows.
// This schema and its constraint exist only inside this test's isolated DB.
func TestInterruptedActivation(t *testing.T) {
	db := operatorTestStore(t)
	ctx := t.Context()
	op := opsCommand("publish")
	op.Data = json.RawMessage(`{"manifest":"before"}`)
	_, err := db.Operate(ctx, op)
	check(t, err)
	before, err := db.Rules(ctx)
	check(t, err)
	op = opsCommand("publish")
	op.Operator = "offline"
	op.Version = before.Version
	op.Data = json.RawMessage(`{"manifest":"next"}`)
	_, err = db.pool.Exec(ctx, `ALTER TABLE operator_requests ADD CONSTRAINT interrupt CHECK(operator_name<>'offline')`)
	check(t, err)
	if _, err = db.Operate(ctx, op); err == nil {
		t.Fatal("write was not interrupted")
	}
	after, err := db.Rules(ctx)
	check(t, err)
	if before.Digest != after.Digest || before.Version != after.Version {
		t.Fatal("partially activated")
	}
	var count int
	check(t, db.pool.QueryRow(ctx, `SELECT count(*) FROM operator_audit WHERE operator_name='offline'`).Scan(&count))
	if count != 0 {
		t.Fatal("partial audit")
	}
	_, err = db.pool.Exec(ctx, `ALTER TABLE operator_requests DROP CONSTRAINT interrupt`)
	check(t, err)
	for range 2 {
		n, e := db.Operate(ctx, op)
		check(t, e)
		if n != before.Version+1 {
			t.Fatal(n)
		}
	}
	check(t, db.pool.QueryRow(ctx, `SELECT count(*) FROM operator_audit WHERE operator_name='offline'`).Scan(&count))
	if count != 1 {
		t.Fatal("duplicated receipt")
	}
}
