"""Entry-owned whisper transport; a successful write is never a delivery ACK.

The host resets after each parsed 66, invalidates before replacing any entry
coordinate/on every non-online phase, and filters callbacks by their client.
chat_state events contain a full bounded snapshot and must not be disk-logged.
"""
import asyncio

from chat import ChatState
from client import ProtocolError

SEND_TIMEOUT = 3
SAFE_INTEGER = 2 ** 53 - 1


class ChatSession:
    def init_chat_session(self):
        self.chat_context = None
        self.chat_state = ChatState(self.epoch)
        self.chat_state.close()

    def _chat_coordinates_current(self, context):
        return (context is not None and type(self.epoch) is int
                and type(self.entry_generation) is int
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _chat_current(self, context):
        return (context is self.chat_context
                and self._chat_coordinates_current(context)
                and self.chat_state.active)

    def chat_snapshot(self):
        context = self.chat_context
        if not self._chat_current(context):
            # The journal may still be needed by an old pending writer. Never
            # export its private history during selection, logout or re-entry.
            return self._inactive_chat(self.epoch, self.entry_generation)
        return dict(self.chat_state.snapshot(), entry_generation=context[4])

    @staticmethod
    def _inactive_chat(epoch, entry_generation):
        empty = ChatState(epoch)
        empty.close()
        return dict(empty.snapshot(), entry_generation=entry_generation)

    def _publish_chat(self):
        self.emit('chat_state', chat=self.chat_snapshot())

    def reset_chat_entry(self):
        """Only a freshly parsed 66 establishes a new journal, not reconnect UI."""
        if (type(self.epoch) is not int or not 0 <= self.epoch <= SAFE_INTEGER
                or type(self.entry_generation) is not int or not 0 <= self.entry_generation <= SAFE_INTEGER
                or self.client is None or getattr(self.client, 'zone', None) is None
                or type(self.world) is not dict):
            raise ValueError('Missing chat entry context')
        self.chat_state.close()
        self.chat_state = ChatState(self.epoch)
        self.chat_context = (self.epoch, self.client, self.world, self.client.zone,
                             self.entry_generation)
        self._publish_chat()

    def invalidate_chat_context(self):
        """Freeze history even on repeated non-online notifications."""
        context = self.chat_context
        self.chat_context = None
        self.chat_state.close()
        if self._chat_coordinates_current(context):
            self._publish_chat()

    def observe_chat(self, body, context=None):
        """Project current 7E/7F atomically; malformed input is metadata only.

        Optional captured context lets a queued callback prove its ownership.
        The synchronous dispatcher may omit it after filtering the source client.
        A 7F is a separate target notice, never an outgoing request result.
        """
        context = self.chat_context if context is None else context
        if not self._chat_current(context):
            return False
        if type(body) is not bytes or not body or body[0] not in (0x7e, 0x7f):
            return False
        try:
            self.chat_state.receive(context[0], body)
        except ValueError:
            # UnicodeDecodeError is a ValueError. Never stringify it: it may
            # expose chat bytes. Invalid chat must not interrupt asset recovery.
            self.emit('chat_diagnostic', reason='invalid_chat_packet',
                      opcode=body[0], bytes=len(body))
            return False
        self._publish_chat()
        return True

    async def whisper_chat(self, obj):
        """Strict HTTP intent, shared request lock, one guarded write per ID."""
        context = self.chat_context
        async with self.request_lock:
            # Existing four-field clients are epoch-bound. New clients echo
            # the entry advertised by the gateway, never a browser counter.
            fields = {'epoch', 'request_id', 'recipient', 'text'}
            if (type(obj) is not dict
                    or set(obj) not in (fields, fields | {'entry_generation'})
                    or type(obj['epoch']) is not int
                    or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch
                    or ('entry_generation' in obj and (
                        type(obj['entry_generation']) is not int
                        or not 0 <= obj['entry_generation'] <= SAFE_INTEGER
                        or obj['entry_generation'] != self.entry_generation))):
                raise ValueError('Invalid or stale chat request fields')
            if (not self._chat_current(context) or self.ready is not True
                    or self.phase != 'online'):
                raise ValueError('Chat session is not ready')
            state = self.chat_state
            epoch, request_id = obj['epoch'], obj['request_id']
            # prepare validates strings/limits and permanently reserves this ID
            # before yielding. No inventory, combat, NPC or economic busy gate.
            payload = state.prepare(epoch, request_id, obj['recipient'], obj['text'])
            if payload is None:
                return {'message': state.request(request_id), 'chat': self.chat_snapshot()}
            self._publish_chat()

            def guard():
                return (self._chat_current(context) and self.chat_state is state
                        and self.ready is True and self.phase == 'online')

            try:
                await asyncio.wait_for(context[1].send_guarded(payload, guard), SEND_TIMEOUT)
            except (Exception, asyncio.CancelledError) as error:
                if state.active:
                    state.uncertain(epoch, request_id)
                if self._chat_current(context) and self.chat_state is state:
                    self._publish_chat()
                if not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            else:
                if guard():
                    state.sent(epoch, request_id)
                    self._publish_chat()
                elif state.active:
                    state.uncertain(epoch, request_id)
                    if self._chat_current(context) and self.chat_state is state:
                        self._publish_chat()
            # A late HTTP completion must not give the former caller a copy
            # of the replacement player's inbox, even with a matching epoch.
            if not self._chat_current(context) or self.chat_state is not state:
                return {'message': dict(epoch=epoch, request_id=request_id,
                                        status='unconfirmed', prior_session=True),
                        'chat': self._inactive_chat(epoch, context[4])}
            return {'message': state.request(request_id), 'chat': self.chat_snapshot()}
