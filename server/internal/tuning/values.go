// Package tuning holds the immutable numeric edition for this single-world process.
package tuning

import (
	"errors"
	"sync/atomic"
)

type Values struct {
	Experience     int `json:"experience"`
	Gold           int `json:"gold"`
	DropPercent    int `json:"drop_percent"`
	RespawnSeconds int `json:"respawn_seconds"`
	MarketPercent  int `json:"market_percent"`
	MixPercent     int `json:"mix_percent"`
	SkillPercent   int `json:"skill_percent"`
	QuestPercent   int `json:"quest_percent"`
	ReviveGP       int `json:"revive_gp"`
	CorePercent    int `json:"core_percent"`
	FusionPercent  int `json:"fusion_percent"`
}

var active atomic.Pointer[Values]

func Defaults() Values { return Values{2, 2, 100, 5, 100, 100, 100, 100, 30, 100, 100} }
func Current() Values {
	if v := active.Load(); v != nil {
		return *v
	}
	return Defaults()
}
func (v Values) Validate() error {
	if v.Experience < 1 || v.Experience > 5 || v.Gold < 1 || v.Gold > 5 || v.DropPercent < 25 || v.DropPercent > 200 ||
		v.RespawnSeconds < 3 || v.RespawnSeconds > 120 || v.MarketPercent < 80 || v.MarketPercent > 300 ||
		v.MixPercent < 50 || v.MixPercent > 300 || v.SkillPercent < 50 || v.SkillPercent > 300 ||
		v.QuestPercent < 50 || v.QuestPercent > 200 || v.ReviveGP < 1 || v.ReviveGP > 1000 || v.CorePercent < 25 || v.CorePercent > 300 || v.FusionPercent < 50 || v.FusionPercent > 150 {
		return errors.New("数值超出发布边界")
	}
	return nil
}
func Apply(v Values) error {
	if err := v.Validate(); err != nil {
		return err
	}
	active.Store(&v)
	return nil
}
func Scale(cost, percent int) int {
	if cost <= 0 {
		return 0
	}
	return cost/100*percent + (cost%100*percent+99)/100
}

func Presets(testWorld bool) map[string]Values {
	standard := Defaults()
	casual := standard
	casual.Experience, casual.Gold, casual.DropPercent, casual.CorePercent, casual.FusionPercent = 3, 3, 125, 150, 110
	out := map[string]Values{"standard": standard, "casual": casual}
	if testWorld {
		test := standard
		test.Experience, test.Gold, test.DropPercent, test.CorePercent, test.FusionPercent = 5, 5, 200, 300, 150
		out["test"] = test
	}
	return out
}
func (v Values) CheckWorld(testWorld bool) error {
	if err := v.Validate(); err != nil {
		return err
	}
	if !testWorld && (v.Experience > 4 || v.Gold > 4) {
		return errors.New("测试倍率仅限隔离测试库")
	}
	return nil
}
