// Package config keeps S1 entirely on the development machine.
package config

import (
	"errors"
	"net/url"
	"path/filepath"
	"strconv"
)

// PostgreSQL listens on private Unix sockets, never a TCP port.
const (
	DevelopmentPGPort = 55447
	CandidatePGPort   = 55437
)

type Config struct {
	Root, Profile, Addr, Socket, Database, DSN string
}

func Local(root, profile string) (Config, error) {
	ports := map[string]string{"play": "19391", "e2e": "19390", "test": "19393", "v03": "19394", "candidate": "18974"}
	port, ok := ports[profile]
	if !ok || !filepath.IsAbs(root) {
		return Config{}, errors.New("invalid local S1 profile or root")
	}
	socket := filepath.Join(root, "var", "s1", profile, "socket")
	database := "lrmm_s1_" + profile
	pgPort := DevelopmentPGPort
	if profile == "candidate" {
		pgPort = CandidatePGPort
	}
	query := url.Values{
		"host":            {socket},
		"port":            {strconv.Itoa(pgPort)},
		"sslmode":         {"disable"},
		"connect_timeout": {"4"},
	}
	return Config{
		Root:     root,
		Profile:  profile,
		Addr:     "[::1]:" + port,
		Socket:   socket,
		Database: database,
		DSN:      "postgres://lrmm_s1@/" + database + "?" + query.Encode(),
	}, nil
}
