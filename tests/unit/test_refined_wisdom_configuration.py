"""T1328 fixed881 configuration. All credentials/query/output are synthetic mocks."""
import _paths
from copy import deepcopy
import hashlib,importlib,io,itertools,json,re,sys,unittest
from pathlib import Path
from unittest.mock import patch
import check_enchant_configuration as d


class WisdomConfigurationTests(unittest.TestCase):
 def setUp(self):self.source,self.query,self.fields,self.expected=d.configuration(material881=True)

 def test_full49_target_binding_unique_effect_and54_bounded_sql(self):
  original=json.loads(self.source.read_bytes());prior=json.loads(d.EVASION_SOURCE.read_bytes())
  self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),'68fdf9eb6f80f0a21360df4317f09ef929e2b52cc1dd675b4273de6efe34be4b')
  self.assertEqual(hashlib.sha256(d.EVASION_SOURCE.read_bytes()).hexdigest(),'5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1')
  targets=[r for r in prior['item_rows']if r['item']in (201,5910)]
  self.assertEqual(original['original_targets'],[dict(item=r['item'],offset=r['offset'],fields=r['fields'],raw_hex=r['row_hex'])for r in targets]);self.assertNotIn('numeric_count',original['item_row'])
  self.assertEqual(original['inherited_windows_source']['sha256'],d.EVASION_SOURCE_SHA256)
  self.assertEqual(original['item_row']['numeric_fields'],{k:int(v)for k,v in original['item_row']['fields'].items()if k!='name'})
  rows={r['item']:r['fields']for r in targets};rows[881]=original['item_row']['fields']
  self.assertEqual(self.expected,[[int(rows[i][f])for f in d.FIELDS]+[1,1,3,1,6]for i in (201,881,5910)])
  self.assertEqual(original['item_row']['offset'],112547)
  self.assertEqual(original['effect_rows'][0]['values'],['881','物品名字','3','1','6','暂无']);self.assertEqual(len(original['effect_rows']),1)
  self.assertEqual(self.fields,list(d.FIELDS)+['item_count','effect881_count','effect881_type','effect881_sub_type','effect881_value'])
  self.assertEqual(len(set(self.fields)),54)
  self.assertEqual(self.query,d.QUERY.replace('e.item_idx=875','e.item_idx=881').replace('IN (201,875,5910)','IN (201,881,5910)'))
  self.assertTrue(self.query.endswith('ORDER BY i.idx LIMIT 4;'));self.assertEqual(self.query.count(';'),1)
  self.assertEqual(set(re.findall(r'FROM (S_Data\.\w+)',self.query)),{'S_Data.s_item','S_Data.s_ItemEffectiveData'})
  self.assertNotRegex(self.query,r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|INTO|UNION|CALL|SET)\b|[\r\n\0]')
  depth,columns=0,1
  for c in self.query[7:self.query.rindex(' FROM S_Data.s_item i')]:
   if c=='(':depth+=1
   elif c==')':depth-=1
   elif c==','and depth==0:columns+=1
  self.assertEqual((depth,columns),(0,54))

 def test_old_six_query_output_pins_and_missing881_lazy_import(self):
  pins=(('87245c6e1db72caf5f617a3b31bd64cff6b7212fd3ebe875331bb5401e00f407', '998573913cb300a09bb1bbde6528860489352a66e4ab21dbee3bc337d4bc5294'), ('1d99feed21a4012d051357e54dd01793b2879f4a70d04e8f588996d384fc71b2', '98325d7cd84e7af8d2f0d25eb284b2e90c6150a0e966773bd035720b7a092957'), ('33e364aa12187b282b4939ef2ea0b144a2c1d9bf762dc8c01134bf07e29b109e', '098ee7aa8d301fabcf3a28f132d2460628c1cb12a4d5242a4e37219bdb06c467'), ('0a92d3674675bde35f76d0d340132b69d1a9822d72a97beb1502390bc5da947e', '14fe631572fd84619091eed26ec639caaa011d29b460b7c22aa0c7a4489f77c5'), ('7ddf9eaf8fba0fe962178605e91feeb7cb428126bc7e3b0db36f6d491c709fcb', '65d7a07730b6a05d2afa7ad632f095ce6c7c824563dcf8d6bb2e80014a2d28aa'), ('8ca6fb255f91e6be423db58a90f1dfa79de2f6f12d434f2c994b77f4a7a80802', 'c6aa1bb251f40ae1be8fa749baac9a48e68ba951d7cc9d2cba8468269a6d4c90'))
  read=Path.read_bytes
  def missing(path):
   if path==self.source:raise FileNotFoundError('Optional881 evidence absent')
   return read(path)
  with patch.object(Path,'read_bytes',missing):
   importlib.reload(d)
   for kw,(qsha,rsha)in zip(({},dict(material876=True),dict(material877=True),dict(material878=True),dict(material879=True),dict(material880=True)),pins):
    _,query,fields,expected=d.configuration(**kw)
    self.assertEqual(hashlib.sha256(query.encode()).hexdigest(),qsha)
    self.assertEqual(hashlib.sha256(json.dumps([fields,expected],separators=(',',':')).encode()).hexdigest(),rsha)
   with self.assertRaises(FileNotFoundError):d.configuration(material881=True)

 def test_every54_result_field_true_int_and_unique_identity(self):
  frozen=deepcopy(self.expected)
  for order in itertools.permutations(self.expected):self.assertTrue(d.classify_rows(list(order),self.expected))
  for column in range(54):
   for v in (self.expected[1][column]+1,True,float(self.expected[1][column]),None,str(self.expected[1][column])):
    rows=deepcopy(self.expected);rows[1][column]=v
    with self.subTest(column=column,v=v):self.assertFalse(d.classify_rows(rows,self.expected))
  for rows in ([],self.expected[:2],self.expected+[self.expected[0]],[self.expected[0]]*3,tuple(self.expected),[self.expected[0][:-1],*self.expected[1:]]):self.assertFalse(d.classify_rows(rows,self.expected))
  self.assertFalse(d.classify_rows(d.configuration(material878=True)[3],self.expected));self.assertEqual(self.expected,frozen)
  self.expected[0][1]=-1;self.assertEqual(d.configuration(material881=True)[3][0][1],5000)

 def test_raw_pin_and_full_original_shape_cannot_fall_back(self):
  read=Path.read_bytes
  for changed in (self.source,d.EVASION_SOURCE):
   with patch.object(Path,'read_bytes',lambda p: b'changed'if p==changed else read(p)):
    with self.assertRaisesRegex(ValueError,'evidence changed'):d.configuration(material881=True)
  original=json.loads(read(self.source))
  for kind in ('order','number','identity','field_missing','offset','numeric_missing','numeric_bool','numeric_mismatch','target_pin','target_binding','effect_duplicate','effect_value','effect_offset'):
   data=deepcopy(original);row=data['item_row']
   if kind=='order':row['fields']=dict(reversed(list(row['fields'].items())))
   elif kind=='number':row['fields']['maxCnt']=999
   elif kind=='identity':row['fields']['idx']='878'
   elif kind=='field_missing':del row['fields']['duration']
   elif kind=='offset':row['offset']+=1
   elif kind=='numeric_missing':del row['numeric_fields']['duration']
   elif kind=='numeric_bool':row['numeric_fields']['duration']=False
   elif kind=='numeric_mismatch':row['numeric_fields']['maxCnt']=998
   elif kind=='target_pin':data['inherited_windows_source']['sha256']='bad'
   elif kind=='target_binding':data['original_targets'][0]['raw_hex']='00'
   elif kind=='effect_duplicate':data['effect_rows']*=2
   elif kind=='effect_value':data['effect_rows'][0]['values'][4]='3'
   else:data['effect_rows'][0]['offset']+=1
   raw=json.dumps(data).encode()
   # Synthetic re-pin exercises shape validation only; production pins remain fixed.
   with self.subTest(kind=kind),patch.object(Path,'read_bytes',lambda p:raw if p==self.source else read(p)),patch.object(d,'WISDOM_SOURCE_SHA256',hashlib.sha256(raw).hexdigest()):
    with self.assertRaises(ValueError):d.configuration(material881=True)

 def test_strict_bool_six_way_exclusion_and_real_cli_before_credentials(self):
  names=('material876','material877','material878','material879','material880','material881')
  for name in names:
   for value in (0,1,None,'881',881,0.0):
    with self.assertRaises(ValueError):d.configuration(**{name:value})
  for size in range(2,len(names)+1):
   for group in itertools.combinations(names,size):
    with self.assertRaises(ValueError):d.configuration(**dict.fromkeys(group,True))
  for kw in ({'item':881},{'query':'SELECT 1'},{'material':881}):
   with self.assertRaises(TypeError):d.configuration(**kw)
  base=['tool','--setup-doc','never-read','--output',str(d.ROOT/'var/t1328-memory-only.json')]
  extras=[['--'+name for name in pair]for pair in itertools.combinations(names,2)]+[['--material881','881'],['--query','SELECT 1'],['--material882']]
  for extra in extras:
   with patch.object(sys,'argv',base+extra),patch.object(d,'load_credentials')as credentials,patch.object(d,'run_fixed_query')as query,patch('sys.stderr',io.StringIO()):
    with self.assertRaises(SystemExit)as e:d.main()
    self.assertEqual(e.exception.code,2);credentials.assert_not_called();query.assert_not_called()
  with patch.object(sys,'argv',base+['--material881']),patch.object(Path,'read_bytes',return_value=b'changed'),patch.object(d,'load_credentials')as credentials,patch.object(d,'run_fixed_query')as query:
   with self.assertRaises(ValueError):d.main()
   credentials.assert_not_called();query.assert_not_called()

 def test_independent_target_rows_missing_duplicate_identity_and_numeric_rejected(self):
  read=Path.read_bytes;original=json.loads(read(d.EVASION_SOURCE))
  for kind in ('missing','duplicate','identity','numeric'):
   target=deepcopy(original);rows=target['item_rows'];row=next(r for r in rows if r['item']==201)
   if kind=='missing':rows.remove(row)
   elif kind=='duplicate':rows.append(deepcopy(row))
   elif kind=='identity':row['fields']['idx']='202'
   else:row['fields']['price']=5000
   raw=json.dumps(target).encode();pin=hashlib.sha256(raw).hexdigest()
   source=json.loads(read(self.source));source['inherited_windows_source']['sha256']=pin;source['original_targets']=[dict(item=r['item'],offset=r['offset'],fields=r['fields'],raw_hex=r['row_hex'])for r in rows if r['item']in (201,5910)];new=json.dumps(source).encode()
   def changed(p):return raw if p==d.EVASION_SOURCE else new if p==self.source else read(p)
   with self.subTest(kind=kind),patch.object(Path,'read_bytes',changed),patch.object(d,'EVASION_SOURCE_SHA256',pin),patch.object(d,'WISDOM_SOURCE_SHA256',hashlib.sha256(new).hexdigest()):
    with self.assertRaises(ValueError):d.configuration(material881=True)

 def run_main(self,*,rows=None,logout=True,error=False,drift=False):
  argv=['tool','--setup-doc','never-read','--output',str(d.ROOT/'var/t1328-memory-only.json'),'--material881']
  calls={};read=Path.read_bytes
  def bytes_for(path):
   calls[path]=calls.get(path,0)+1;raw=read(path)
   return raw+b'drift'if drift and path==Path(d.__file__)and calls[path]>1 else raw
  with patch.object(sys,'argv',argv),patch.object(d,'load_credentials',return_value={'synthetic':'private-marker'})as credentials,patch.object(d,'run_fixed_query',return_value=dict(tabular_rows=deepcopy(self.expected if rows is None else rows),console_logged_out=logout),side_effect=RuntimeError('private-marker')if error else None)as query,patch.object(d.subprocess,'check_output',return_value='mock-head\n'),patch.object(Path,'read_bytes',bytes_for),patch.object(Path,'write_text')as write,patch('sys.stdout',io.StringIO())as stdout:
   code=d.main()
  credentials.assert_called_once_with(Path('never-read'));query.assert_called_once_with({'synthetic':'private-marker'},self.query,allowed_queries=(self.query,))
  write.assert_called_once();text=write.call_args.args[0];self.assertNotIn('private-marker',text+stdout.getvalue())
  return code,json.loads(text)

 def test_main_one_exact_query_and_report_without_old_current_config(self):
  code,r=self.run_main();self.assertEqual(code,0);self.assertIs(r['complete'],True)
  self.assertEqual(r['query'],self.query);self.assertEqual(r['fields'],self.fields);self.assertEqual(r['expected_original'],self.expected)
  self.assertIs(r['read_only'],True);self.assertIs(r['actual_game_server'],False)
  self.assertIn(self.source.relative_to(d.ROOT).as_posix(),r['source_sha256'])
  self.assertIn(d.EVASION_SOURCE.relative_to(d.ROOT).as_posix(),r['source_sha256'])
  self.assertIn('tests/unit/test_refined_wisdom_configuration.py',r['source_sha256'])
  self.assertFalse(any('current-configuration' in key for key in r['source_sha256']))
  self.assertEqual(set(r),{'read_only','actual_game_server','source_commit','source_sha256','observed_at_utc','query','fields','expected_original','complete','console_logged_out','limits','rows','diagnostic','source_hashes_stable'})

 def test_main_bad_result_close_drift_and_error_fail_once(self):
  for kwargs in ({'rows':self.expected[:2]},{'logout':False},{'logout':1},{'drift':True},{'error':True}):
   with self.subTest(kwargs=kwargs):
    code,r=self.run_main(**kwargs);self.assertEqual(code,1);self.assertIs(r['complete'],False)
    if kwargs.get('error'):self.assertEqual(r['error_type'],'RuntimeError')

if __name__=='__main__':unittest.main()
