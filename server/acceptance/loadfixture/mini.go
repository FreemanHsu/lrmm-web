//go:build v010mini

package main

const (
	root       = "/Users/jun/lrmm-v010"
	outputRoot = root + "/var/s7"
	name       = "candidate"
	profile    = root + "/var/s1/" + name
	socket     = profile + "/socket"
	database   = "lrmm_s1_" + name
)
