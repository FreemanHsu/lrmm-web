package httpapi

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestConfigPreferenceScope(t *testing.T) {
	const host = "[::1]:18974"
	api := New(host, nil, http.NotFoundHandler(), nil)
	api.InstallationID = "dea01c4ca767569a798e82f54ac1d541"
	for i := 0; i < 2; i++ {
		w := httptest.NewRecorder()
		api.ServeHTTP(w, httptest.NewRequest("GET", "http://"+host+"/api/config", nil))
		var got struct {
			ID   string `json:"installation_id"`
			CSRF string `json:"csrf"`
		}
		if w.Code != 200 || w.Header().Get("Cache-Control") != "no-store" || json.Unmarshal(w.Body.Bytes(), &got) != nil ||
			got.ID != api.InstallationID || len(got.CSRF) != 64 || got.CSRF == got.ID {
			t.Fatal("expected a stable, uncached preference scope independent of credentials")
		}
	}
}
