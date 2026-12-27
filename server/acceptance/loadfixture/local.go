//go:build !v010mini

package main

import "lrmm/internal/config"

const (
	root       = "/Users/jun/.codex/worktrees/server-v0-10/lrmm-web"
	outputRoot = root + "/var/s7"
	name       = "e2e"
	pgPort     = config.DevelopmentPGPort
	profile    = root + "/var/s1/" + name
	socket     = profile + "/socket"
	database   = "lrmm_s1_" + name
)
