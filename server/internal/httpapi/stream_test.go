package httpapi

import (
	"bytes"
	"encoding/json"
	"fmt"
	"net/http/httptest"
	"testing"

	"lrmm/internal/session"
)

func TestSSEExactFrames(t *testing.T) {
	w := httptest.NewRecorder()
	r := httptest.NewRequest("GET", "/api/events", nil)
	events := make(chan session.Event, 3)
	var want bytes.Buffer
	want.WriteString(": subscribed\n\n")
	for i := range 3 {
		ev := session.Event{ID: int64(8 + i), Type: "world", State: session.Snapshot{World: map[string]any{"message": "<你好>\r\ndata: 123", "extra": string(bytes.Repeat([]byte("x"), 100000))}}}
		data, err := json.Marshal(ev)
		if err != nil {
			t.Fatal(err)
		}
		fmt.Fprintf(&want, "id: %d\ndata: %s\n\n", ev.ID, data)
		events <- ev
	}
	close(events)
	stream(w, r, events)
	if !bytes.Equal(w.Body.Bytes(), want.Bytes()) || !w.Flushed {
		t.Fatal("SSE framing or flush changed")
	}
}
