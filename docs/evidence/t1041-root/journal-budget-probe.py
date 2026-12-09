"""Offline exact-budget revision-width probe; no service/runtime access."""
import tempfile
from pathlib import Path
from unittest.mock import patch
import quest_handoff_journal as m
from test_quest_handoff_journal import IDENTITY, CONTEXT, BASELINE, envelope

with tempfile.TemporaryDirectory() as root:
    j = m.QuestHandoffJournal(Path(root).resolve() / 'j')
    for epoch in range(7, 15):
        j.advance_epoch(epoch)
    e = envelope(epoch=14)
    j.prepare(IDENTITY, e, context=CONTEXT, baseline=BASELINE, sequence=10)
    budget = m._budget(j._data)
    print({'prepared_revision': j.revision, 'reserved_budget': budget})
    with patch.object(m, 'MAX_BYTES', budget):
        try:
            record = j.mark_may_have_sent(IDENTITY, e['request_id'], sequence=12)
        except ValueError as exc:
            print({'mark_error': str(exc), 'faulted': j.faulted,
                   'delivery': j.lookup(IDENTITY, e['request_id'])['delivery']})
        else:
            print({'mark_ok': True, 'revision': j.revision,
                   'faulted': j.faulted, 'delivery': record['delivery']})
