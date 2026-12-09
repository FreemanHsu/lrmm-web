"""Current own-character effects from complete66 and incremental45 only."""
from skill_effects import (skill_effects, reset_skill_effect_state,
    apply_skill_effect_snapshot, reduce_skill_effects)


class SkillEffectSession:
    def init_skill_effects(self):
        self._skill_effect_state = None
        self._skill_effect_context = None

    def reset_skill_effect_entry(self):
        player = self.world['player']
        rows = player['effects']
        # Keep the legacy entry projection compatible; names are now evidenced
        # as skill/effect, not creature kind or a pet slot.
        tail = bytes([len(rows)]) + bytes(v for row in rows for v in (row['kind'], row['slot']))
        state = reset_skill_effect_state(self.epoch, player['entity_id'])
        self._skill_effect_state = apply_skill_effect_snapshot(state, tail,
            epoch=self.epoch, entity=player['entity_id'])
        self._skill_effect_context = (self.epoch, self.client, self.world, getattr(self.client, 'zone', None))
        self.world['skill_effects'] = self._skill_effect_state.public()

    def invalidate_skill_effects(self):
        self._skill_effect_context = None
        self._skill_effect_state = None
        if self.world:
            entity = self.world.get('player', {}).get('entity_id')
            self.world['skill_effects'] = (reset_skill_effect_state(self.epoch, entity).public()
                if type(entity) is int and 0 <= entity <= 65535 else None)

    def observe_skill_effect_state(self, body):
        event = skill_effects(body)
        context = self._skill_effect_context
        if (not context or not self.world or self.epoch != context[0]
                or self.client is not context[1] or self.world is not context[2]
                or getattr(self.client, 'zone', None) is not context[3]):
            self.emit('skill_effects_ignored', reason='No current own effect context')
            return None
        if event['kind'] != 3 or event['entity'] != self.world['player']['entity_id']:
            self.emit('skill_effects_other', event=event)
            return None
        try:
            state = reduce_skill_effects(self._skill_effect_state, event, epoch=self.epoch)
        except ValueError:
            self.invalidate_skill_effects()
            raise
        self._skill_effect_state = state
        self.world['skill_effects'] = state.public()
        self.world['player']['effects'] = [{'kind':r['skill'], 'slot':r['effect']}
            for r in self.world['skill_effects']['effects']]
        self.emit('skill_effects', state=state.public(), delta=event)
        return event
