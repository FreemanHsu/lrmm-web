import tempfile
from pathlib import Path
from unittest import TestCase

from tools.build_avatar import WEAPON_BANKS, build_avatar, UnsupportedAppearance


class GearMotion(TestCase):
    def test_banks_do_not_expand_the_default_build_or_accept_other_professions(self):
        with tempfile.TemporaryDirectory() as folder:
            for bank, weapons in WEAPON_BANKS.items():
                for hero,weapon in enumerate(weapons):
                    for change in ({'bank':bank,'hero':(hero+1)%4},
                                   {'bank':None,'hero':hero},
                                   {'bank':True,'hero':hero}):
                        with self.assertRaises(UnsupportedAppearance):
                            build_avatar(folder,folder,change['hero'],weapon,0,bank=change['bank'])
            self.assertEqual(list(Path(folder).iterdir()),[])
