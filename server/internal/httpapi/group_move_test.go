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

func TestGroupActionsHaveDistinctShapes(t *testing.T) {
	for _, tc := range []struct {
		path, body string
		ok         bool
	}{
		{"move", `{"action":"group_move","x":100,"y":120,"members":["hero","a"]}`, true},
		{"game", `{"action":"group_attack","target":"m","members":["a","b"]}`, true},
		{"game", `{"action":"group_attack","target":"m","members":["hero","a","b"]}`, true},
		{"move", `{"action":"group_attack","target":"m","members":["a","b"]}`, false},
		{"game", `{"action":"group_move","members":["hero","a"]}`, false},
		{"game", `{"action":"attack","members":["hero","a"]}`, false},
		{"game", `{"action":"group_attack","target":"m","members":["a","hero"]}`, false},
		{"game", `{"action":"group_attack","target":"m","members":["a","a"]}`, false},
		{"game", `{"action":"group_attack","target":"m","members":["a"]}`, false},
		{"game", `{"action":"group_attack","target":"m"}`, false},
	} {
		if decode([]byte(tc.body), fields["/api/"+tc.path], &session.Request{}) != tc.ok {
			t.Fatal(tc)
		}
	}
}
