// Package config keeps S1 entirely on the development machine.
package config

import (
	"errors"
	"net/url"
	"path/filepath"
)

type Config struct {
	Root, Profile, Addr, Socket, Database, DSN string
}

func Local(root, profile string) (Config, error) {
	ports := map[string]string{"play": "19041", "e2e": "19040", "test": "19043", "v03": "19044", "candidate": "18974"}
	port, ok := ports[profile]
	if !ok || !filepath.IsAbs(root) {
		return Config{}, errors.New("invalid local S1 profile or root")
	}
	socket := filepath.Join(root, "var", "s1", profile, "socket")
	database := "lrmm_s1_" + profile
	pgPort := "55447"
	if profile == "candidate" {
		pgPort = "55437"
	}
	query := url.Values{
		"host":            {socket},
		"port":            {pgPort},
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
