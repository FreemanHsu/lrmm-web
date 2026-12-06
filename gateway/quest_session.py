"""Synchronous quest/title projection adapter, awaiting dispatcher integration.

Reset only after a completely parsed 66 installs world. Invalidate before any
entry/connection replacement and on every non-online phase notification. Route
42/43/57 before adding to seen; False means ignored, ValueError means invalid.
The owning dispatcher must filter old client callbacks before calling here.
"""
import copy

from quest_state import (parse_nickname_update, parse_quest_snapshot,
                         parse_quest_update)


class QuestSession:
    def init_quest_session(self):
        self.quest_context = None
        self.quest_last_sequence = None

    def _quest_coordinates_current(self, context):
        return (context is not None and type(self.epoch) is int
                and type(self.entry_generation) is int
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _quest_current(self):
        # A fully parsed new 66, not a stale phase string, establishes entry.
        # Every non-online notification must invalidate even if unchanged.
        return self._quest_coordinates_current(self.quest_context)

    def _emit_quests(self):
        self.emit('quests_state', quests=copy.deepcopy(self.world['quests']),
                  complete=self.world['quests_snapshot_complete'])

    def reset_quest_entry(self):
        """Install an incomplete baseline belonging only to this real entry."""
        if (type(self.epoch) is not int or type(self.entry_generation) is not int
                or self.client is None or getattr(self.client, 'zone', None) is None
                or not isinstance(self.world, dict)
                or not isinstance(self.world.get('player'), dict)
                or type(self.world['player'].get('nickname')) is not int
                or not 0 <= self.world['player']['nickname'] <= 65535
                or type(self.skill_rx_seq) is not int or self.skill_rx_seq < 0):
            raise ValueError('Missing quest entry context')
        context = (self.epoch, self.client, self.world, self.client.zone,
                   self.entry_generation)
        self.world.update(quests={}, quests_snapshot_complete=False)
        self.quest_context = context
        self.quest_last_sequence = self.skill_rx_seq
        self._emit_quests()
        self.emit('nickname', nickname=self.world['player']['nickname'])

    def invalidate_quest_context(self):
        """Latch old packets out; only publish invalidation in its own context."""
        context = self.quest_context
        self.quest_context = None
        self.quest_last_sequence = None
        if self._quest_coordinates_current(context):
            self.world['quests_snapshot_complete'] = False
            self._emit_quests()

    def observe_quest(self, body):
        """Apply one valid current packet atomically, without actions or ACKs.

        False is stale/unhandled. A malformed current packet raises before any
        state, event or sequence change. The shared receive sequence belongs to
        the owner; this adapter never adds to seen or changes global readiness.
        """
        if not self._quest_current():
            return False
        sequence = self.skill_rx_seq
        if type(sequence) is not int or sequence < 0:
            raise ValueError('Invalid quest receive sequence')
        if self.quest_last_sequence is not None and sequence <= self.quest_last_sequence:
            return False
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid quest/title packet type or length')
        body = bytes(body)
        opcode = body[0]
        if opcode == 0x43:
            quests = parse_quest_snapshot(body)
            complete = True
        elif opcode == 0x42:
            update = parse_quest_update(body)
            quests = copy.deepcopy(self.world['quests'])
            quests[str(update['quest'])] = update['state']
            complete = self.world['quests_snapshot_complete']
        elif opcode == 0x57:
            nickname = parse_nickname_update(body)
        else:
            return False
        # No await or callbacks occur between validation and committing state.
        if opcode == 0x57:
            self.world['player']['nickname'] = nickname
        else:
            self.world.update(quests=quests, quests_snapshot_complete=complete)
        self.quest_last_sequence = sequence
        if opcode == 0x57:
            self.emit('nickname', nickname=nickname)
        else:
            self._emit_quests()
        return True
