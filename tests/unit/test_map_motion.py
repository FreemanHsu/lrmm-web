"""Build boundary can be exercised without access to private game art."""
import tempfile
from pathlib import Path
import unittest

from build_map_motion import build


class MotionInputs(unittest.TestCase):
    def test_modified_source_is_rejected_before_an_atlas_is_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            client=Path(tmp)
            objects=client/'data/objects'
            objects.mkdir(parents=True)
            for extension in ('ina','an'):
                (objects/f'ob043.{extension}').write_bytes(b'not an original frame')
            with self.assertRaisesRegex(ValueError,'Unverified motion source ob043'):
                build(client,client)
            self.assertFalse(list(client.glob('map-motion.*')))
