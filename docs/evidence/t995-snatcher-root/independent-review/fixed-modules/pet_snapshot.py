"""Initial 67 enumeration barrier; see docs/research/core-entry-barrier.md.

The caller owns the connection/entry epoch, parses packets before observing them,
and discards this instance on a parse error, conflict or session boundary. Only a
successfully parsed 68 may finish it. Completion does not imply global readiness.
"""


class PetSnapshot:
    def __init__(self):
        self.complete = False
        self.records = {}

    def observe(self, pet):
        """Remember initial full records from pet_entry without mutating the pet.

        Once complete, later valid 67 packets are normal authoritative updates;
        they neither conflict with nor replace these initial comparison records.
        """
        if self.complete:
            return
        key = f'{pet["storage"]}:{pet["slot"]}'
        record = pet['record_hex']
        if key in self.records and self.records[key] != record:
            raise ValueError('Conflicting initial pet record')
        self.records[key] = record

    def finish(self):
        """Called after successful 68 parsing, including for an empty snapshot."""
        self.complete = True
