package session

import (
	"context"
	"errors"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"time"
)

func (s *Service) Status() Window {
	m := &s.metrics
	m.mu.Lock()
	defer m.mu.Unlock()
	v := m.last
	v.Online = m.data.Online
	v.Commits = nil
	v.Checkpoints = nil
	v.Steps = nil
	return v
}

// Complete the durable compare-and-swap before making new prices or rewards
// visible. Both player operations and death events serialize on gameMu.
func (s *Service) Publish(ctx context.Context, op store.OperatorChange, v tuning.Values) error {
	if err := v.Validate(); err != nil {
		return err
	}
	s.multi.Lock()
	defer s.multi.Unlock()
	s.gameMu.Lock()
	defer s.gameMu.Unlock()
	n, err := s.db.Operate(ctx, op)
	if err != nil {
		if store.Code(err) != "" {
			return err
		}
		recovery, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		defer cancel()
		n, err = s.db.Operate(recovery, op)
		if err != nil {
			select {
			case <-s.emergency:
			default:
				close(s.emergency)
			}
			return err
		}
	}
	if n != op.Version+1 {
		return errors.New("unexpected rules revision")
	}
	if err := tuning.Apply(v); err != nil {
		return err
	}
	s.arena.Configure(v)
	s.edition++
	return nil
}

// Serialize an operator suspension with admission and the final checkpoint.
// Locking just this player also keeps its movement and combat step stationary.
func (s *Service) Disable(ctx context.Context, op store.OperatorChange) error {
	s.admission.Lock()
	defer s.admission.Unlock()
	s.mu.Lock()
	var l *lease
	for _, active := range s.leases {
		if active.account == op.Account {
			l = active
			break
		}
	}
	s.mu.Unlock()
	if l != nil {
		l.mu.Lock()
		defer l.mu.Unlock()
		if l.timer != nil && l.state.Ready {
			l.flush()
			if l.pending != nil || len(l.wear) != 0 {
				return errors.New("checkpoint pending")
			}
		}
	}
	_, err := s.db.Operate(ctx, op)
	if l != nil && (err == nil || store.Code(err) == "") {
		l.revoke()
	}
	return err
}

func (s *Service) Configure() { s.arena.Configure(tuning.Current()) }
