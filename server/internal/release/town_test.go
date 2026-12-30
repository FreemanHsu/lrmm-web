package release

import (
	"bytes"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func TestTownCapability(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	v := tuning.Defaults()
	installed := b
	b = &Build{ID: phase19}
	current, err := b.Encode(v)
	if err != nil || !bytes.HasPrefix(current, []byte(`{"save_profile":"town19-v1",`)) {
		t.Fatal("town revision", err)
	}
	old := *b
	old.ID = phase18
	previous, err := old.Encode(v)
	if err != nil || !bytes.Equal(previous, bytes.Replace(bytes.Replace(current, []byte(b.ID), []byte(phase18), 1), []byte(townProfile), []byte(itemProfile), 1)) {
		t.Fatal("unexpected predecessor", err)
	}
	for _, p := range []*Build{b, &old} {
		expected, foreign := current, previous
		if p == &old {
			expected, foreign = foreign, expected
		}
		if got, err := p.UpgradeValues(expected); err != nil || got != v {
			t.Fatal(err)
		}
		other := itemProfile
		if p == &old {
			other = townProfile
		}
		for _, bad := range [][]byte{foreign, bytes.Replace(expected, []byte(profileFor(p.ID)), []byte(""), 1), bytes.Replace(expected, []byte(profileFor(p.ID)), []byte(other), 1), bytes.Replace(expected, []byte(profileFor(p.ID)), []byte("unknown"), 1)} {
			if _, err := p.UpgradeValues(bad); err == nil {
				t.Fatal("mixed profile was accepted")
			}
		}
	}
	ix, err := installed.index()
	if err != nil {
		t.Fatal(err)
	}
	prior := *ix
	prior.profile = itemProfile
	for zone, p := range maps.Homes() {
		save := store.Assets{Home: zone}
		if (ix.canRead(save) == nil) != (zone != "057") || prior.canRead(save) == nil {
			t.Fatal("home", zone)
		}
		if !ix.position(p) || prior.position(p) != (zone == "057" || zone == "111") {
			t.Fatal("home layer", p)
		}
	}
	for _, zone := range []string{"035", "003", "59", "000", "059 "} {
		if ix.canRead(store.Assets{Home: zone}) == nil {
			t.Fatal("invalid home", zone)
		}
	}
	if ix.canRead(store.Assets{}) != nil || prior.canRead(store.Assets{}) != nil {
		t.Fatal("default home")
	}
	seen := map[string]bool{}
	for _, n := range maps.Towns() {
		for _, d := range n.Choices {
			if !ix.position(d.Position) {
				t.Fatal(n.Target, d)
			}
			if !prior.position(d.Position) {
				if d.Layer != 254 {
					t.Fatal("old landing rejected", d)
				}
				seen[d.Map] = true
			}
		}
	}
	for _, zone := range []string{"035", "059", "060", "063", "067"} {
		p := maps.Home(zone)
		if zone == "035" {
			if !seen[zone] {
				t.Fatal("missing sentry")
			}
		} else if !ix.atlas.TownOnly(p) {
			t.Fatal(zone)
		}
		delete(seen, zone)
	}
	if len(seen) != 0 {
		t.Fatal("additional changed layers", seen)
	}
}
