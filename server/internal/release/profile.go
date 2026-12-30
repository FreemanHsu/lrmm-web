package release

import "lrmm/content"

// Revision bytes are checked canonically by every released executable.
// A profile outside Values makes pre-item binaries fail closed even after the
// last new consumable is gone. Only known older manifests omit this field.
// This is a rules capability; the database schema remains 015.
const itemProfile = "items18-v1"
const townProfile = "town19-v1"
const storyProfile = "story20-v1"
const phase19 = "c2ffc4308d8c6bc1a328c7b558ed888266b0eb903ba778598f0c8f28d1492022"
const phase18 = "e7626c9c721f11eac13c7f6776cec1f3d45f901a8c7149e81e6ff8378c466556"
const phase17 = "7d411868069c0a0991daeaef81d24acf0ba6e6bed81a3258e357ff1f909117cd"

func profileFor(id string) string {
	switch id {
	case phase19:
		return townProfile
	case phase18:
		return itemProfile
	case content.Base, phase17,
		"2442f5ffd93d1dd0daf2b493aded5780f19a36db5badf27272c98f6d2a8d6808",
		"9b6b7a552fa8a33c5506d397fc8b9cdbee737dfc37ab90289b9f318e016183be",
		"2ab45d5647b2383ccc7d5f13995e83347e2747b5264a3595fbca6a5fa5129563",
		"81b85b12e8f5e88ae924b6ffd4d370671a4d8807a512c3f703e70a6d585238b1",
		"eaa1b2cce72d3861b8fc75e536f005237dcde08ada09bcf79ae5b7e2374b6b80",
		"dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa":
		return ""
	}
	return storyProfile
}

func supportsTown(profile string) bool { return profile == townProfile || profile == storyProfile }
