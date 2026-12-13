package main

import (
	"encoding/json"
	"errors"
	"golang.org/x/crypto/bcrypt"
	"io"
	"lrmm/internal/admin"
	"os"
)

// Read a fresh control roster only on stdin. Store no cleartext passwords.
// The caller installs the private output under a new, previously unused path.
func operatorFile(input io.Reader, output io.Writer) error {
	var entries []struct{ Name, Role, Password string }
	if err := json.NewDecoder(io.LimitReader(input, 32768)).Decode(&entries); err != nil || len(entries) == 0 {
		return errors.New("invalid admin input")
	}
	var roster []admin.Identity
	names := map[string]bool{}
	for _, e := range entries {
		if e.Name == "" || len(e.Name) > 48 || names[e.Name] || len(e.Password) < 8 || len(e.Password) > 72 ||
			e.Role != "viewer" && e.Role != "operator" && e.Role != "maintainer" {
			return errors.New("invalid admin entry")
		}
		hash, err := bcrypt.GenerateFromPassword([]byte(e.Password), bcrypt.DefaultCost)
		if err != nil {
			return err
		}
		names[e.Name] = true
		roster = append(roster, admin.Identity{Name: e.Name, Role: e.Role, Hash: string(hash)})
	}
	if f, ok := output.(*os.File); ok {
		st, err := f.Stat()
		if err != nil || !st.Mode().IsRegular() || st.Mode().Perm()&0077 != 0 {
			return errors.New("choose a private regular output file")
		}
	}
	return json.NewEncoder(output).Encode(roster)
}
