// Package store persists accounts, leases, characters, assets and receipts.
package store

import (
	"errors"
	"strings"
	"unicode"
	"unicode/utf8"

	"lrmm/internal/maps"

	"golang.org/x/text/cases"
	"golang.org/x/text/unicode/norm"
)

type Stats struct {
	Str  int `json:"str"`
	Dex  int `json:"dex"`
	Aim  int `json:"aim"`
	Luck int `json:"luck"`
	HP   int `json:"hp"`
	MP   int `json:"mp"`
}

type Template struct {
	ID    string `json:"id"`
	Type  int    `json:"type"`
	Name  string `json:"name"`
	Head  int    `json:"head"`
	Stats Stats  `json:"stats"`
}

// Templates returns a fresh copy of the local-v1 presets documented in README.md.
func Templates() []Template {
	return []Template{
		{"0", 0, "迪特", 8569, Stats{6, 5, 5, 5, 100, 50}},
		{"1", 1, "简", 10719, Stats{5, 6, 5, 5, 100, 50}},
		{"2", 2, "芬莉", 5624, Stats{5, 5, 6, 5, 100, 50}},
		{"3", 3, "波伊", 605, Stats{5, 5, 5, 6, 100, 50}},
	}
}

type Character struct {
	ID               string `json:"id"`
	Slot             int    `json:"slot"`
	Name             string `json:"name"`
	Level            int    `json:"level"`
	Experience       string `json:"experience"`
	Gold             string `json:"gold"`
	Map              string `json:"map"`
	Cell             [2]int `json:"cell"`
	Template         string `json:"template"`
	Type             int    `json:"type"`
	Head             int    `json:"head"`
	Stats            Stats  `json:"stats"`
	EntryLayer       int    `json:"entry_layer"`
	PositionRevision int64  `json:"-"`
	ContentVersion   int    `json:"content_version"`
}

type Operation struct {
	RequestID   string `json:"request_id"`
	Digest      string `json:"-"`
	Kind        string `json:"kind"`
	Version     int64  `json:"version"`
	SelectionID int64  `json:"selection_id"`
	CharacterID string `json:"character_id"`
	Slot        int    `json:"slot"`
	Result      string `json:"result,omitempty"`
}

type rejection string

func (r rejection) Error() string { return string(r) }

// Code intentionally does not expose database errors.
func Code(err error) string {
	var r rejection
	if errors.As(err, &r) {
		return string(r)
	}
	return ""
}

func normalizeName(input string) (string, string, error) {
	if strings.IndexFunc(input, unicode.IsControl) >= 0 {
		return "", "", rejection("INVALID_NAME")
	}
	name := norm.NFC.String(strings.TrimSpace(input))
	if n := utf8.RuneCountInString(name); n < 2 || n > 12 {
		return "", "", rejection("INVALID_NAME")
	}
	for _, r := range name {
		if !unicode.IsLetter(r) && !unicode.IsDigit(r) {
			return "", "", rejection("INVALID_NAME")
		}
	}
	return name, norm.NFC.String(cases.Fold().String(name)), nil
}

type Pet struct {
	// Empty identity fields belong to an unmodified pre-individual save.
	MixCount  int    `json:"mix_count,omitempty"`
	Origin    string `json:"origin,omitempty"`
	Sex       string `json:"sex,omitempty"`
	Focus     string `json:"focus,omitempty"`
	Petrified bool   `json:"petrified,omitempty"`
	IV        int    `json:"iv,omitempty"`
	Bound     bool   `json:"bound,omitempty"`
	Protected bool   `json:"protected,omitempty"`
	ID        string `json:"id"`
	Kind      int    `json:"kind"`
	Place     string `json:"place"`
	Slot      int    `json:"slot"`
	Level     int    `json:"level"`
	XP        int    `json:"xp"`
	HP        int    `json:"hp"`
	MP        int    `json:"mp"`
	MaxHP     int    `json:"max_hp"`
	MaxMP     int    `json:"max_mp"`
	Bonus     int    `json:"bonus"`
	Gear      Item   `json:"gear"`
}

type Assets struct {
	// The empty value is the original 057 checkpoint, including legacy saves.
	Home         string          `json:"home,omitempty"`
	PetDex       map[int]bool    `json:"pet_dex,omitempty"`
	RecipeDex    map[string]bool `json:"recipe_dex,omitempty"`
	MixMiss      map[string]int  `json:"mix_miss,omitempty"`
	MixBound     map[string]bool `json:"mix_bound,omitempty"`
	MaterialMiss map[int]int     `json:"material_miss,omitempty"`
	BoundGold    int             `json:"bound_gold,omitempty"`
	BoundBank    int             `json:"bound_bank,omitempty"`
	PetCursor    int             `json:"pet_cursor,omitempty"`
	Skills       map[string]int  `json:"skills"`
	Quests       map[int]int     `json:"quests"`
	Flags        map[int]int     `json:"flags"`
	Pets         []Pet           `json:"pets"`
	Pity         map[int]int     `json:"pity"`
	MixXP        map[int]int     `json:"mix_xp,omitempty"`
	MixSkill     int             `json:"mix_skill"`
	Version      int64           `json:"version"`
	Points       int             `json:"points"`
	Auto         bool            `json:"auto"`
	Bag          []Item          `json:"bag"`
	Gear         map[string]Item `json:"gear"`
	Vault        []Item          `json:"vault"`
	Bank         string          `json:"bank"`
	Grants       map[string]bool `json:"grants"`

	// The cooldown belongs to the character across stacks and recipients.
	MedicineReady map[int]int64 `json:"medicine_ready,omitempty"`
}
type Item struct {
	// Absolute server time in milliseconds. Only a ruins pass has this field.
	ExpiresAt int64 `json:"expires_at,omitempty"`
	// WornMS is cumulative online time for timed pet equipment. No clock
	// timestamp is persisted, so time in storage or offline never counts.
	WornMS  int    `json:"worn_ms,omitempty"`
	Upgrade int    `json:"upgrade,omitempty"`
	Misses  int    `json:"misses,omitempty"`
	Bound   bool   `json:"bound,omitempty"`
	ID      string `json:"id"`
	Kind    int    `json:"kind"`
	Qty     int    `json:"qty"`
	Slot    int    `json:"slot"`
}
type Drop struct {
	ID        string `json:"id"`
	Kind      int    `json:"kind"`
	Qty       int    `json:"qty"`
	Owner     string `json:"owner"`
	Map       string `json:"map"`
	Cell      [2]int `json:"cell"`
	Protected int64  `json:"protected"`
	Expires   int64  `json:"expires"`
}

// StoryExchange is the offer resolved by the server, never an HTTP payload.
// Preserve a server draw, when one was needed, for the locked second check.
type StoryExchange struct {
	HeroNext    func(int) int
	Site        string
	Choice      string
	Slot        *int
	Confirmed   bool
	Range, Draw int
}

// Change describes one character's post-step state with its pre-step asset version.
type Change struct {
	Story      *StoryExchange `json:"-"`
	TownOrigin maps.Position  `json:"-"`
	TownTarget string         `json:"-"` // resolved guide or checkpoint attendant
	TownPass   string         `json:"-"` // exact instance presented, never consumed
	// Resolved instance proved to the NPC. No client-selected expiry or charge.
	PassageID    string `json:"-"`
	ScrollTarget string `json:"-"`
	// Milliseconds of active duty since the last checkpoint, by gear ID.
	PetWear map[string]int `json:"-"`
	// Resolved owner instance, never deserialized from a request.
	ProtectionTarget string `json:"-"`
	// Ephemeral ordered inputs for the durable pity transition. Never client data.
	MixParents  [2]string    `json:"-"`
	ReviveFee   int          `json:"revive_fee,omitempty"`
	Settlements []Settlement `json:"settlements,omitempty"`
	Now         int64        `json:"now"`
	Account     string       `json:"account"`
	Epoch       int64        `json:"epoch"`
	Hero        Character    `json:"hero"`
	Assets      Assets       `json:"assets"`
	Op          Operation    `json:"op"`
	Spawn       []Drop       `json:"spawn"`
	Pickup      string       `json:"pickup"`
	Kill        string       `json:"kill"`
	Reason      string       `json:"reason"`
}
