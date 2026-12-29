package session

import "context"

// The directory has no ownership, recipe, live position or other player data.
func (s *Service) PetGuide(ctx context.Context, token string) Result {
	l, err := s.lock(ctx, token)
	if l == nil {
		return err
	}
	defer l.mu.Unlock()
	if !l.state.Ready {
		return failure(409, "INVALID_STATE")
	}
	rows, e := s.fieldGuide.Read(s.atlas)
	if e != nil {
		return failure(500, "GUIDE_UNAVAILABLE")
	}
	return Result{200, map[string]any{"pets": rows}}
}
