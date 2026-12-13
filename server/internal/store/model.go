// Package store persists S1 accounts, exclusive leases, characters and receipts.
package store

import (
	"errors"
	"strings"
	"unicode"
	"unicode/utf8"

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
