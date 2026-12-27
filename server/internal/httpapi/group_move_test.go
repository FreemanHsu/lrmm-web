package httpapi

import (
	"lrmm/internal/session"
	"testing"
)

func TestGroupMoveShape(t *testing.T) {
	allowed := fields["/api/move"]
	for _, input := range []string{
		`{"action":"hero_move","x":92,"y":110}`,
		`{"action":"pet_group_move","members":["a","b"],"x":92,"y":110}`,
		`{"action":"pet_move","target":"a","x":92,"y":110}`,
	} {
		if !decode([]byte(input), allowed, &session.Request{}) {
			t.Fatal(input)
		}
	}
	for _, input := range []string{
		`{"action":"pet_group_move"}`,
		`{"action":"pet_group_move","members":[]}`,
		`{"action":"pet_group_move","members":["a",null]}`,
		`{"action":"pet_group_move","members":["a","a"]}`,
		`{"action":"pet_group_move","members":["a","b","c","d"]}`,
		`{"action":"pet_group_move","target":"a","members":["a"]}`,
		`{"action":"pet_group_move","members":["a"],"members":["b"]}`,
		`{"action":"move","members":["a"]}`,
		`{"action":"hero_move","members":["a"]}`,
	} {
		if decode([]byte(input), allowed, &session.Request{}) {
			t.Fatal(input)
		}
	}
}
