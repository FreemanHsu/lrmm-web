// Package release binds each numeric revision to a verified game content build.
package release

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"time"

	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

type Revision struct {
	SaveProfile string        `json:"save_profile,omitempty"`
	Manifest    string        `json:"manifest"`
	Values      tuning.Values `json:"values"`
}
type Build struct {
	TestWorld bool            `json:"-"`
	ID        string          `json:"id"`
	Catalog   json.RawMessage `json:"catalog"`
	Counts    map[string]int  `json:"counts"`
}

func Compile() (*Build, error) {
	if content.Err != nil {
		return nil, content.Err
	}
	a, err := maps.Load()
	if err != nil {
		return nil, err
	}
	zones := a.Zones()
	travel := map[string][]maps.Position{}
	passages := map[string]maps.Passage{}
	gates := map[string][]maps.Gate{}
	edges := map[string][]string{}
	total := 0
	for _, z := range zones {
		id := z["map"]
		if p, ok := a.Passage(id); ok {
			passages[id] = p
		}
		gates[id], travel[id] = a.Gates(id), a.Travel(id)
		for _, g := range gates[id] {
			edges[id] = append(edges[id], g.To)
			total++
		}
		for _, dest := range travel[id] {
			edges[id] = append(edges[id], dest.Map)
		}
	}
	for _, z := range zones {
		id := z["map"]
		seen := map[string]bool{id: true}
		queue := []string{id}
		for len(queue) > 0 {
			cur := queue[0]
			queue = queue[1:]
			for _, dst := range edges[cur] {
				if !seen[dst] {
					seen[dst] = true
					queue = append(queue, dst)
				}
			}
		}
		if len(seen) != len(zones) {
			return nil, fmt.Errorf("no directed return path from %s", id)
		}
	}
	encounters, abilities, err := combat.Publication(a)
	if err != nil {
		return nil, err
	}
	market, err := economy.Publication(a)
	if err != nil {
		return nil, err
	}
	companions, err := pets.Publication()
	if err != nil {
		return nil, err
	}
	missions, err := quests.Publication(a)
	if err != nil {
		return nil, err
	}
	kinds := map[int]bool{}

	for _, x := range encounters {
		kinds[x.Kind] = true
		for _, d := range x.Drops {
			if economy.StackLimit(d[0]) < 1 {
				return nil, fmt.Errorf("unknown item %d", d[0])
			}

		}
	}
	for _, q := range missions {
		if kind := q["kill"].(int); kind != 0 && (combat.MobName(q["map"].(string), kind) == "" || combat.IsBoss(q["map"].(string), kind)) {
			return nil, fmt.Errorf("unknown hunt %d", kind)
		}
		if kind := q["boss"].(int); kind != 0 && !combat.IsBoss(q["map"].(string), kind) {
			return nil, fmt.Errorf("unknown bounty %d", kind)
		}
	}
	tales, err := storyPublication(a)
	if err != nil {
		return nil, err
	}
	if err := validateGraph(a, encounters, companions, missions, tales); err != nil {
		return nil, err
	}
	companions["mix_book"] = map[string]int{"item": 3316, "percent": 130, "attempt": 1}
	cat := map[string]any{"save_profile": storyProfile, "story": tales, "town": maps.Towns(), "homes": maps.Homes(), "pace": combat.PacePublication(), "extension": content.Current, "maps": zones, "atlas": maps.Digest(), "travel": travel, "passages": passages, "gates": gates, "resources": a.MapAssets(),
		"encounters": encounters, "market": market, "companions": companions, "skills": abilities, "quests": missions}
	raw, err := json.Marshal(cat)
	if err != nil {
		return nil, err
	}
	fingerprint := sha256.Sum256(raw)
	counts := map[string]int{"maps": len(zones), "gates": total, "encounters": len(encounters), "monsters": len(kinds), "quests": len(missions), "skills": len(abilities),
		"recipes": len(companions["recipes"].([][6]int)), "pets": len(companions["pets"].(map[int]any)), "items": len(market["effects"].(map[int]any))}
	return &Build{ID: hex.EncodeToString(fingerprint[:]), Catalog: raw, Counts: counts}, nil
}
func (b *Build) Encode(v tuning.Values) (json.RawMessage, error) {
	if err := v.CheckWorld(b.TestWorld); err != nil {
		return nil, err
	}
	return json.Marshal(Revision{SaveProfile: profileFor(b.ID), Manifest: b.ID, Values: v})
}
func (b *Build) Decode(raw json.RawMessage) (tuning.Values, error) {
	var rev Revision
	if err := json.Unmarshal(raw, &rev); err != nil {
		return tuning.Values{}, err
	}
	if rev.Manifest != b.ID {
		return tuning.Values{}, errors.New("数据包指纹与可执行文件不一致")
	}
	normalized, err := b.Encode(rev.Values)
	if err != nil || !bytes.Equal(raw, normalized) {
		return tuning.Values{}, errors.New("发布数据缺少字段、重复或超出范围")
	}
	return rev.Values, nil
}

// UpgradeValues only accepts the exact prior byte representation. New fields
// are initialized once at the version boundary; all other keys stay mandatory.
func (b *Build) UpgradeValues(raw json.RawMessage) (tuning.Values, error) {
	if b.ID != content.Base {
		return b.Decode(raw)
	}
	if !bytes.HasSuffix(raw, []byte("}}")) {
		return tuning.Values{}, errors.New("invalid legacy revision")
	}
	upgraded := append(bytes.Clone(raw[:len(raw)-2]), []byte(`,"core_percent":100,"fusion_percent":100}}`)...)
	return b.Decode(upgraded)
}
func (b *Build) Start(ctx context.Context, db *store.Store) (store.RuleRevision, error) {
	r, err := db.Rules(ctx)
	if err != nil {
		return r, err
	}
	if r.Version == 0 {
		data, e := b.Encode(tuning.Defaults())
		if e != nil {
			return r, e
		}
		_, err = db.Operate(ctx, store.OperatorChange{Operator: "bootstrap", Role: "maintainer", Action: "publish", RequestID: "initial-" + b.ID, Data: data, At: time.Now().UnixMilli()})
		if err != nil {
			return r, err
		}
		r, err = db.Rules(ctx)
		if err != nil {
			return r, err
		}
	}
	values, err := b.Decode(r.Data)
	if err != nil {
		return r, err
	}
	return r, tuning.Apply(values)
}

func Preview(v tuning.Values) map[string]int {
	// Fixed 100 eligible kills at base 24 XP and 20 GP with a 20% shared roll.
	return map[string]int{"core": tuning.Scale(40, v.CorePercent), "chance": min(100, tuning.Scale(80, v.FusionPercent)), "xp": 2400 * v.Experience, "gp": 2000 * v.Gold, "shared": 20 * v.DropPercent / 100,
		"potion": tuning.Scale(20, v.MarketPercent), "fusion": tuning.Scale(100, v.MixPercent), "skill": tuning.Scale(10, v.SkillPercent),
		"restoration": v.ReviveGP, "quest": tuning.Scale(600, v.QuestPercent), "respawn": v.RespawnSeconds}
}
