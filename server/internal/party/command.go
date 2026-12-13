package party

import (
	"crypto/rand"
	"time"
)

// Apply is called by the server with authenticated IDs. friends describes
// the invitation pair at issuance. Travel does not invalidate an invitation.
func (e *Engine) Apply(actor string, cmd Command, friends bool, now time.Time) string {
	e.expireInvites(now)
	if _, ok := e.online[actor]; !ok || actor == "" {
		return "PARTY_OFFLINE"
	}
	r := e.byMember[actor]
	switch cmd.Action {
	case "create":
		if r != nil {
			return "PARTY_BUSY"
		}
		r = &roster{id: rand.Text(), leader: actor, mode: "round"}
		e.groups[r.id] = r
		e.admit(r, actor)
		return ""
	case "accept", "reject", "cancel":
		return e.respond(actor, cmd)
	case "invite", "remove", "leave", "transfer", "mode":
		if r == nil || cmd.Key != r.id || cmd.Version != r.version {
			return "PARTY_STALE"
		}
	default:
		return "INVALID_REQUEST"
	}
	if cmd.Action == "leave" {
		e.depart(r, actor)
		return ""
	}
	if actor != r.leader {
		return "PARTY_DENIED"
	}
	switch cmd.Action {
	case "invite":
		return e.invite(r, cmd.Target, friends, now)
	case "mode":
		if cmd.Mode != "round" && cmd.Mode != "random" {
			return "INVALID_REQUEST"
		}
		if r.mode != cmd.Mode {
			r.mode = cmd.Mode
			r.version++
		}
	case "remove", "transfer":
		if cmd.Target == actor || e.byMember[cmd.Target] != r {
			return "PARTY_DENIED"
		}
		if cmd.Action == "remove" {
			e.depart(r, cmd.Target)
		} else {
			if _, ok := e.online[cmd.Target]; !ok {
				return "PARTY_OFFLINE"
			}
			e.setLeader(r, cmd.Target)
			r.version++
		}
	}
	return ""
}

func (e *Engine) invite(r *roster, target string, friends bool, now time.Time) string {
	if len(r.seats) >= Capacity {
		return "PARTY_FULL"
	}
	to, ok := e.online[target]
	if !ok || target == "" {
		return "PARTY_OFFLINE"
	}
	if e.byMember[target] != nil {
		return "PARTY_BUSY"
	}
	from := e.online[r.leader]
	if !friends && (from.Map == "" || from.Map != to.Map) {
		return "PARTY_RANGE"
	}
	for _, v := range e.invites {
		if v.Group == r.id && v.Target == target {
			return "PARTY_BUSY"
		}
	}
	key := rand.Text()
	e.invites[key] = Invitation{ID: key, Group: r.id, From: r.leader, FromName: from.Name, Target: target, TargetName: to.Name, Expires: now.Add(InvitationTTL).UnixMilli()}
	return ""
}

func (e *Engine) respond(actor string, cmd Command) string {
	v, ok := e.invites[cmd.Key]
	if !ok {
		return "PARTY_INVITE"
	}
	if cmd.Action == "cancel" {
		if actor != v.From {
			return "PARTY_DENIED"
		}
		delete(e.invites, cmd.Key)
		return ""
	}
	if actor != v.Target {
		return "PARTY_DENIED"
	}
	if cmd.Action == "reject" {
		delete(e.invites, cmd.Key)
		return ""
	}
	r := e.groups[v.Group]
	if r == nil || r.leader != v.From {
		return "PARTY_INVITE"
	}
	if _, ok := e.online[v.From]; !ok {
		return "PARTY_OFFLINE"
	}
	if e.byMember[actor] != nil {
		return "PARTY_BUSY"
	}
	if len(r.seats) >= Capacity {
		return "PARTY_FULL"
	}
	e.admit(r, actor)
	return ""
}
