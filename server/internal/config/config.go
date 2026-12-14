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
	ports := map[string]string{"play": "18801", "e2e": "18872", "test": "18803", "v03": "18804", "candidate": "18874"}
	port, ok := ports[profile]
	if !ok || !filepath.IsAbs(root) {
		return Config{}, errors.New("invalid local S1 profile or root")
	}
	socket := filepath.Join(root, "var", "s1", profile, "socket")
	database := "lrmm_s1_" + profile
	query := url.Values{
		"host":            {socket},
		"port":            {"55437"},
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
