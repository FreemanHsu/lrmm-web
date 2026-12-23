import unittest

from tools.build_avatar import UnsupportedAppearance, _equipment


class EmptyEquipmentTests(unittest.TestCase):
    def test_tiger_appearance_fields_fail_closed(self):
        for item, kind, fields in ((6102, 'armor', (1, 0)), (6111, 'weapon', (0, 1)),
                                   (6111, 'weapon', (1, 3)), (6108, 'weapon', (0, 2))):
            value = dict(item=item, item_type=fields[0], image_number=fields[1])
            with self.subTest(item=item, fields=fields), self.assertRaises(UnsupportedAppearance):
                _equipment({item: value}, item, kind)

    def test_zero_bypasses_catalog_even_if_a_row_zero_exists(self):
        for kind in ('weapon', 'armor'):
            self.assertEqual(_equipment({0: {'item': 0, 'item_type': 5, 'image_number': 19}}, 0, kind),
                             {'item': 0, 'item_type': None, 'image_number': None, 'empty': True})

    def test_unknown_nonzero_and_nonordinary_never_become_empty(self):
        for kind in ('weapon', 'armor'):
            for catalog, item in (({}, 42), ({42: {'item_type': 1, 'image_number': 0}}, 42),
                                  ({42: {'item_type': 5, 'image_number': 1}}, 42)):
                with self.subTest(kind=kind, catalog=catalog), self.assertRaises(UnsupportedAppearance):
                    _equipment(catalog, item, kind)

    def test_only_explicit_integer_zero_is_empty(self):
        for value in (None, False, True, '0', 0.0, -1, b'0'):
            for kind in ('weapon', 'armor'):
                with self.subTest(value=value, kind=kind), self.assertRaises(UnsupportedAppearance):
                    _equipment({}, value, kind)
