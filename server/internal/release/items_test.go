package release

import (
	"bytes"
	"encoding/json"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func TestItemSaveProfile(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	previous := *b
	// Check the exact edition which introduced this marker, including after
	// later releases start carrying their own revision capabilities.
	b.ID = phase18
	previous.ID = phase17
	values := tuning.Defaults()
	prior, err := previous.Encode(values)
	if err != nil || bytes.Contains(prior, []byte("save_profile")) {
		t.Fatal("prior revision changed", err)
	}
	if got, err := previous.UpgradeValues(prior); err != nil || got != values {
		t.Fatal("prior publication cannot be upgraded", err)
	}
	raw, err := b.Encode(values)
	if err != nil || !bytes.HasPrefix(raw, []byte(`{"save_profile":"items18-v1",`)) {
		t.Fatal("missing capability", err)
	}
	// The published 015 control program re-marshals after decoding. Even
	// with a matching manifest, a revision with the marker must differ.
	var legacy struct {
		Manifest string        `json:"manifest"`
		Values   tuning.Values `json:"values"`
	}
	if err := json.Unmarshal(raw, &legacy); err != nil || legacy.Manifest != b.ID || legacy.Values != values {
		t.Fatal("unexpected revision", err)
	}
	old, err := json.Marshal(legacy)
	if err != nil || bytes.Equal(old, raw) || !bytes.Equal(bytes.Replace(old, []byte(b.ID), []byte(phase17), 1), prior) {
		t.Fatal("pre-item revision boundary", err)
	}
	for _, corrupt := range [][]byte{old, bytes.Replace(raw, []byte(itemProfile), []byte("other"), 1),
		bytes.Replace(raw, []byte(b.ID), []byte(phase17), 1)} {
		if _, err := b.UpgradeValues(corrupt); err == nil {
			t.Fatal("accepted a spliced revision")
		}
	}
}

func TestItemSaveIndex(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	old := *ix
	old.profile, old.layers253 = "", nil
	base := store.Assets{Bag: []store.Item{{ID: "old", Kind: 431, Qty: 1}}}
	if old.canRead(base) != nil || ix.canRead(base) != nil {
		t.Fatal("old stack")
	}
	for _, saved := range []store.Assets{
		{Grants: map[string]bool{"expedition": true}},
		{MedicineReady: map[int]int64{4368: 317}},
		{Vault: []store.Item{{ID: "expired", Kind: 8178, Bound: true, ExpiresAt: 1, Qty: 1}}},
		{Bag: []store.Item{{ID: "book", Kind: 3316, Bound: true, Qty: 1}}},
		{Bag: []store.Item{{ID: "tint", Kind: 807, Qty: 1}}},
	} {
		if err := ix.canRead(saved); err != nil || old.canRead(saved) == nil {
			t.Fatal("unsafe save transition", saved, err)
		}
	}
	for _, k := range []int{3316, 8115, 8593} {
		item := store.Item{ID: "present", Kind: k, Bound: true, Qty: 1}
		if ix.canRead(store.Assets{Bag: []store.Item{item}}) != nil ||
			ix.canRead(store.Assets{Vault: []store.Item{item}}) != nil ||
			old.canRead(store.Assets{Vault: []store.Item{item}}) == nil ||
			ix.drop(k, 1) || old.drop(k, 1) {
			t.Fatal("grant-only item provenance", k)
		}
	}
	for _, k := range []int{4367, 3705, 8178, 170, 808} {
		if !ix.drop(k, 1) || old.drop(k, 1) {
			t.Fatal("missing ground item capability", k)
		}
	}
	for class, spec := range store.Templates() {
		if !old.appearance(class, spec.Head) || !ix.appearance(class, spec.Head) ||
			!ix.appearance(class, store.DyeColor(807)) || old.appearance(class, store.DyeColor(807)) ||
			ix.appearance(class, -1) || ix.appearance(-1, spec.Head) {
			t.Fatal("hair support", class)
		}
	}
	p := maps.Position{Map: "060", Cell: maps.Cell{69, 79}, Layer: 253}
	if !ix.position(p) || old.position(p) {
		t.Fatal("passage landing layer")
	}
}
