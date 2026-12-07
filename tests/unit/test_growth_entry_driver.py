"""T407 passive driver rejects allocation and unverified bottle quantities."""
import _paths
import importlib.util
import json
import unittest

spec=importlib.util.spec_from_file_location('growth_entry_driver',_paths.ROOT/'tools/check_growth_entry.py')
driver=importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


class GrowthEntryDriverTests(unittest.TestCase):
    def setUp(self):
        self.prior=json.loads((_paths.ROOT/driver.PRIOR).read_text())
        self.current=driver.copy(self.prior['after_public'])

    def test_selected_reentry_accepts_known_985_not_arbitrary_asset_semantics(self):
        self.current['player']['hp']-=1
        self.current['player']['stats'][10]-=1
        self.current['inventory']['pocket']['0']['duration']-=5
        driver.candidate(self.current,self.prior)

    def test_zero_points_and_exact_saved_source_required(self):
        for field,value in [('free_points',True),('free_points',1)]:
            current=driver.copy(self.current);current['player'][field]=value
            with self.assertRaises(driver.helper.HarnessFailure):driver.candidate(current,self.prior)
        for field,value in [('count',986),('item',3705),('duration',1),('option',1)]:
            current=driver.copy(self.current);current['inventory']['pocket']['18'][field]=value
            with self.assertRaises(driver.helper.HarnessFailure):driver.candidate(current,self.prior)

    def test_selected_gear_and_gp_remain_required(self):
        for change in ('gold','equipment','pocket'):
            current=driver.copy(self.current)
            if change=='gold':current['player']['gold']-=1
            elif change=='equipment':current['inventory']['equipment'].pop('6')
            else:current['inventory']['pocket']['19']=driver.copy(current['inventory']['pocket']['18'])
            with self.assertRaises(driver.helper.HarnessFailure):driver.candidate(current,self.prior)

    def test_no_allocation_or_asset_or_external_request(self):
        for path in ('/api/player/allocate','/api/inventory/use-hp','/api/equipment/equip','/api/move'):
            self.assertFalse(driver.permitted('POST',driver.base.ORIGIN+path,set(),'role',True,{}))
        self.assertFalse(driver.permitted('GET','http://example.com/',{'/'},'role',True))
        self.assertFalse(driver.permitted('GET',driver.base.ORIGIN+'/api/state?x=1',set(),'role',True))
        self.assertTrue(driver.permitted('GET',driver.base.ORIGIN+'/api/state',set(),'role',True))

    def test_budget_is_single_login_select_logout(self):
        budget=driver.Budget()
        for path in driver.POSTS:budget.claim(path)
        for path in (*driver.POSTS,'/api/player/allocate'):
            with self.assertRaises(driver.helper.HarnessFailure):budget.claim(path)


if __name__=='__main__':unittest.main()
