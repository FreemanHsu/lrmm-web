//go:build perf86

package httpapi

import (
	"fmt"
	"lrmm/internal/session"
	"net/http"
	"net/http/httptest"
	"testing"
)

type perfSink struct {
	header http.Header
	n      int
}

func (w *perfSink) Header() http.Header               { return w.header }
func (w *perfSink) WriteHeader(int)                   {}
func (w *perfSink) Flush()                            {}
func (w *perfSink) Write(p []byte) (int, error)       { w.n += len(p); return len(p), nil }
func (w *perfSink) WriteString(s string) (int, error) { w.n += len(s); return len(s), nil }
func BenchmarkS86Stream(b *testing.B) {
	for _, n := range []int{50, 100, 200, 300} {
		b.Run(fmt.Sprintf("%d", n), func(b *testing.B) {
			ev := session.PerfEvent(n)
			req := httptest.NewRequest("GET", "/api/events", nil)
			w := &perfSink{header: make(http.Header)}
			b.ReportAllocs()
			b.ResetTimer()
			for range b.N {
				ch := make(chan session.Event, 1)
				ch <- ev
				close(ch)
				stream(w, req, ch)
			}
			b.StopTimer()
			b.ReportMetric(float64(w.n)/float64(b.N), "bytes/frame")
		})
	}
}
