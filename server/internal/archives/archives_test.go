package archives

import (
	"context"
	"encoding/json"
	"math"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func ok(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func scratch(t *testing.T) string {
	t.Helper()
	root, err := filepath.EvalSymlinks(t.TempDir())
	ok(t, err)
	ok(t, os.Chmod(root, 0700))
	return root
}

func specimen(t *testing.T, base, name string, at int64) metadata {
	t.Helper()
	d := filepath.Join(base, name)
	ok(t, os.Mkdir(d, 0700))
	digest, err := hash(strings.NewReader("test bytes"))
	ok(t, err)
	m := metadata{totals: totals{Schema: 11, RulesVersion: 1, Manifest: digest, RulesDigest: digest},
		Name: name, Database: database, At: at, CompletedAt: at + 2, Bytes: 10, DatabaseBytes: 20, SHA256: digest, SoftwareSHA256: digest, Postgres: "17.4"}
	raw, err := json.Marshal(m)
	ok(t, err)
	ok(t, os.WriteFile(filepath.Join(d, metaFile), raw, 0600))
	ok(t, os.WriteFile(filepath.Join(d, dumpFile), []byte("test bytes"), 0600))
	return m
}

const example = "b-20261214T073020Z-0123456789abcdef"

func TestPrivateListing(t *testing.T) {
	base := scratch(t)
	a := ArchiveStore{backups: base}
	m := specimen(t, base, example, 1)
	other := specimen(t, base, "b-20261214T073021Z-abcdef0123456789", 2)
	ok(t, os.Mkdir(filepath.Join(base, ".partial-"+example), 0700))
	list, err := a.List()
	ok(t, err)
	if len(list) != 2 || list[0].Name != other.Name || list[1].At != 1 || list[1].Bytes != 10 {
		t.Fatal(list)
	}
	found, f, err := a.inspect(example)
	ok(t, err)
	defer f.Close()
	if found != m {
		t.Fatal("metadata did not round trip")
	}
	for _, name := range []string{"", ".", "..", "/tmp", example + "/..", "../" + example, example + "\n", "-f", "file.dump", example + ".extra"} {
		if _, _, err := a.inspect(name); err == nil {
			t.Fatalf("accepted %q", name)
		}
	}
	if a.Run(t.Context(), "backup", example) == nil || a.Run(t.Context(), "unknown", "") == nil {
		t.Fatal("arbitrary command")
	}
}

func TestRejectedArchive(t *testing.T) {
	for _, mode := range []string{"permission", "symlink", "hardlink", "invalid_json", "truncated", "checksum", "wrong_db", "private_directory"} {
		t.Run(mode, func(t *testing.T) {
			base := scratch(t)
			a := ArchiveStore{backups: base}
			m := specimen(t, base, example, 1)
			dir := filepath.Join(base, example)
			path := filepath.Join(dir, dumpFile)
			switch mode {
			case "permission":
				ok(t, os.Chmod(path, 0644))
			case "private_directory":
				ok(t, os.Chmod(dir, 0755))
			case "symlink":
				ok(t, os.Rename(path, path+".tmp"))
				ok(t, os.Symlink(path+".tmp", path))
			case "hardlink":
				ok(t, os.Link(path, path+".copy"))
			case "invalid_json":
				ok(t, os.WriteFile(filepath.Join(dir, metaFile), []byte("{"), 0600))
			case "truncated":
				ok(t, os.WriteFile(path, []byte("x"), 0600))
			case "checksum":
				ok(t, os.WriteFile(path, []byte("lost bytes"), 0600))
				f, err := privateFile(path)
				ok(t, err)
				defer f.Close()
				// A same-length mutation must be caught before pg_restore is spawned.
				if err := a.verify(t.Context(), f, m); err == nil || !strings.Contains(err.Error(), "SHA-256") {
					t.Fatal(err)
				}
				return
			case "wrong_db":
				m.Database = "lrmm_s1_play"
				raw, err := json.Marshal(m)
				ok(t, err)
				ok(t, os.WriteFile(filepath.Join(dir, metaFile), raw, 0600))
			}
			rows, err := a.List()
			if err != nil || len(rows) != 1 || !rows[0].Invalid {
				t.Fatal("expected an isolated, unusable archive", rows, err)
			}
		})
	}
}

func TestConfinement(t *testing.T) {
	for _, config := range [][3]string{
		{"/test", "/x/bin", "lrmm_s1_play"}, {"/test", "/x/bin", "postgres://example"},
		{"relative", "/x/bin", database}, {"/a/../b", "/x/bin", database}, {"/a,'b", "/x/bin", database},
		{"/example", "relative", database}, {"/example", "/bin/pg_dump", database},
	} {
		if _, err := newStore(config[0], config[1], config[2]); err == nil || !strings.Contains(err.Error(), "fixed candidate") {
			t.Fatal(config, err)
		}
	}
	if socketLength("/"+strings.Repeat("长", 40)) == nil {
		t.Fatal("expected byte length limit")
	}
	ok(t, socketLength("/Users/test/var/s1/restores/r12345678"))
	if capacity(scratch(t), math.MaxInt64, 3) == nil {
		t.Fatal("capacity overflow")
	}
	if !snapshotID.MatchString("00000003-0000001B-1") || snapshotID.MatchString("bad name") || version17.MatchString("postgres (PostgreSQL) 16.9") {
		t.Fatal("unexpected version or snapshot format")
	}
	t.Setenv("PGSERVICE", "untrusted")
	if environment() == nil {
		t.Fatal("inherited PostgreSQL environment")
	}
	t.Setenv("LRMM_MAINTAINER", "never-passed")
	a := ArchiveStore{bin: "/example/bin"}
	cmd := a.command(context.Background(), "pg_dump", argsFor("/example/var/s1/candidate")...)
	args := strings.Join(cmd.Args, " ")
	if !strings.Contains(args, "--host /example/var/s1/candidate/socket --port 55437 --username lrmm_s1 --dbname lrmm_s1_candidate --no-password") ||
		strings.Contains(strings.Join(cmd.Env, " "), "untrusted") || strings.Contains(strings.Join(cmd.Env, " "), "never-passed") {
		t.Fatal("unexpected command arguments")
	}
}

func TestAtomicDirectory(t *testing.T) {
	base := scratch(t)
	a := ArchiveStore{backups: base}
	name := ".partial-" + example
	ok(t, os.Mkdir(filepath.Join(base, name), 0700))
	rows, err := a.List()
	ok(t, err)
	if len(rows) != 0 {
		t.Fatal("partial archive visible")
	}
	ok(t, syncDir(base))
}
