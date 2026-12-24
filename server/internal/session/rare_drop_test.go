package session

import (
	"encoding/json"
	"testing"
)

func TestGroundRareMarker(t *testing.T) {
	for kind, want := range map[int]bool{5917: true, 5905: false, 376: false, coreBase + 195: true, coreBase + 2: false} {
		row := visibleDrop{Kind: kind, Rare: rareDrop(kind)}
		raw, err := json.Marshal(row)
		if err != nil {
			t.Fatal(err)
		}
		var data map[string]any
		if err = json.Unmarshal(raw, &data); err != nil {
			t.Fatal(err)
		}
		if got, ok := data["rare"]; ok != want || want && got != true {
			t.Fatal(kind, got)
		}
	}
}
