package combat

// Effect is a private rendering fact, never an input, durable receipt or RNG
// source. Derive it where the roll, absorption and actual HP limits are known.
type Effect struct {
	Kind       string `json:"kind"`
	Source     string `json:"source"`
	SourceKind string `json:"source_kind"`
	Target     string `json:"target"`
	TargetKind string `json:"target_kind"`
	Skill      string `json:"skill,omitempty"`
	Amount     int    `json:"amount"`
	Critical   bool   `json:"critical,omitempty"`
	Dead       bool   `json:"dead,omitempty"`
	Resource   int    `json:"resource,omitempty"`
	Points     int    `json:"points,omitempty"`
}

func (o *Outcome) emit(e Effect) {
	o.Effects = append(o.Effects, e)
}

func (o *Outcome) strike(e Effect, rolled, damage, hp int, critical bool) {
	switch {
	case rolled == 0:
		e.Kind = "miss"
	case damage == 0:
		e.Kind = "guard"
	default:
		e.Kind = "hit"
		e.Amount = min(hp, damage)
		e.Dead = damage >= hp
		e.Critical = critical
	}
	o.emit(e)
}

func (x cast) effect(kind string) Effect {
	e := Effect{Kind: kind, SourceKind: "hero", Source: x.owner, Skill: x.key}
	if x.petID != "" {
		e.SourceKind, e.Source = "pet", x.petID
	}
	e.TargetKind, e.Target = e.SourceKind, e.Source
	if x.target != "" {
		e.TargetKind, e.Target = "monster", x.target
	}
	return e
}

func (o *Outcome) healing(x cast, kind, target string, amount int) {
	e := x.effect("heal")
	e.TargetKind, e.Target, e.Amount = kind, target, amount
	o.emit(e)
}

// Casting reports only this player's accepted channel, not a hit.
func (a *Arena) Casting(id string) (Effect, bool) {
	x, ok := a.casts[id]
	return x.effect("cast"), ok
}

func describeDefense(name string, rolled, damage int, critical bool) string {
	if rolled > 0 && damage == 0 {
		return name + "抵挡"
	}
	return describe(name, damage, critical)
}
