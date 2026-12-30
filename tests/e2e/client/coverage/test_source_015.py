"""HEAD companion coverage. The client-11 runner and its 120-direction pin stay frozen."""
import csv
import re
import unittest

from ..extension.build import go
from ..source_catalog import ROOT, source_catalog


class CompanionCoverage(unittest.TestCase):
    def test_published_directions(self):
        book = source_catalog()['catalog']['companions']
        recipes = book['recipes']
        self.assertEqual(len(recipes), 130)
        self.assertEqual(set(book['pets']) - book['cores'].keys(), {'53', '137', '302', '312', '315'})
        with (ROOT / 'server/content/inventory/mix.tsv').open(encoding='utf-8') as file:
            reviewed = {tuple(map(int, row['key'].split('+'))): [
                int(row['name']), int(row['main_grade']), int(row['sub_grade'])]
                for row in csv.DictReader(file, delimiter='\t') if row['status'] == 'verified'}
        for main, sub, product, mg, sg, fee in recipes:
            self.assertEqual(reviewed[main, sub], [product, mg, sg])
            self.assertGreater(fee, 0)

        # In HEAD the domain suite actually breeds 137 and trains both parents.
        # Match every successful case to the installed source table, including fees.
        log = go('test', '-mod=readonly', '-count=1', '-v', '-run',
                 '^TestHuntRecipesThroughRevival$', './internal/pets').decode()
        played = re.findall(r'direction=(\d+)\+(\d+) result=(\d+) grades=(\d+),(\d+) price=(\d+)', log)
        self.assertEqual(sorted([int(n) for n in row] for row in played), sorted(recipes))
