"""Fixed878 configuration only; no real credentials, console, output or network."""
import _paths
from copy import deepcopy
import hashlib,io,itertools,json,re,sys,unittest
from pathlib import Path
from unittest.mock import patch
import check_enchant_configuration as d


class StrengthConfigurationTests(unittest.TestCase):
 def setUp(self):self.source,self.query,self.fields,self.expected=d.configuration(material878=True)

 def test_complete_original49_unique_effect_and_exact_bounded_sql(self):
  original=json.loads(self.source.read_bytes());rows={r['item']:r['fields']for r in original['item_rows']}
  self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),'5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1')
  self.assertEqual(self.expected,[[int(rows[i][f])for f in d.FIELDS]+[1,1,3,1,3]for i in (201,878,5910)])
  self.assertEqual(original['effects']['878'][0][1],['878','物品名字','3','1','3','暂无']);self.assertEqual(len(original['effects']['878']),1)
  self.assertEqual(self.fields,list(d.FIELDS)+['item_count','effect878_count','effect878_type','effect878_sub_type','effect878_value'])
  self.assertEqual(len(set(self.fields)),54)
  self.assertEqual(self.query,d.QUERY.replace('e.item_idx=875','e.item_idx=878').replace('IN (201,875,5910)','IN (201,878,5910)'))
  self.assertTrue(self.query.endswith('ORDER BY i.idx LIMIT 4;'));self.assertEqual(self.query.count(';'),1)
  self.assertEqual(set(re.findall(r'FROM (S_Data\.\w+)',self.query)),{'S_Data.s_item','S_Data.s_ItemEffectiveData'})
  self.assertNotRegex(self.query,r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|INTO|UNION|CALL|SET)\b|[\r\n\0]')
  depth,columns=0,1
  for c in self.query[7:self.query.rindex(' FROM S_Data.s_item i')]:
   if c=='(':depth+=1
   elif c==')':depth-=1
   elif c==','and depth==0:columns+=1
  self.assertEqual((depth,columns),(0,54))

 def test_old_three_query_bytes_shape_and_lazy_availability(self):
  pins=[('87245c6e1db72caf5f617a3b31bd64cff6b7212fd3ebe875331bb5401e00f407','998573913cb300a09bb1bbde6528860489352a66e4ab21dbee3bc337d4bc5294'),('1d99feed21a4012d051357e54dd01793b2879f4a70d04e8f588996d384fc71b2','98325d7cd84e7af8d2f0d25eb284b2e90c6150a0e966773bd035720b7a092957'),('33e364aa12187b282b4939ef2ea0b144a2c1d9bf762dc8c01134bf07e29b109e','098ee7aa8d301fabcf3a28f132d2460628c1cb12a4d5242a4e37219bdb06c467')]
  with patch.object(d,'STRENGTH_SOURCE',Path('missing-new-only-source.json')):
   for kw,(qsha,rsha)in zip(({},dict(material876=True),dict(material877=True)),pins):
    _,query,fields,expected=d.configuration(**kw)
    self.assertEqual(hashlib.sha256(query.encode()).hexdigest(),qsha)
    self.assertEqual(hashlib.sha256(json.dumps([fields,expected],separators=(',',':')).encode()).hexdigest(),rsha)
   with self.assertRaises(FileNotFoundError):d.configuration(material878=True)
  with patch.object(Path,'read_bytes',return_value=b'changed'):
   with self.assertRaisesRegex(ValueError,'evidence changed'):d.configuration(material878=True)

 def test_all54_columns_and_unique_identity_strictness(self):
  before=deepcopy(self.expected)
  for order in itertools.permutations(self.expected):self.assertTrue(d.classify_rows(list(order),self.expected))
  for column in range(54):
   for value in (self.expected[1][column]+1,True,float(self.expected[1][column]),None,str(self.expected[1][column])):
    rows=deepcopy(self.expected);rows[1][column]=value
    with self.subTest(column=column,value=value):self.assertFalse(d.classify_rows(rows,self.expected))
  for rows in ([],self.expected[:2],self.expected+[self.expected[0]],[self.expected[0]]*3,tuple(self.expected),[self.expected[0][:-1],*self.expected[1:]]):self.assertFalse(d.classify_rows(rows,self.expected))
  self.assertFalse(d.classify_rows(d.configuration(material877=True)[3],self.expected));self.assertEqual(self.expected,before)
  self.expected[0][1]=-1;self.assertEqual(d.configuration(material878=True)[3][0][1],5000)

 def test_original_shape_and_effect_validation_after_test_pin(self):
  original=json.loads(self.source.read_bytes())
  for bad in ('order','number','identity','duplicate','missing','effect_duplicate','effect_value'):
   data=deepcopy(original);row=next(r for r in data['item_rows']if r['item']==878)
   if bad=='order':row['fields']=dict(reversed(list(row['fields'].items())))
   elif bad=='number':row['fields']['maxCnt']=999
   elif bad=='identity':row['fields']['idx']='877'
   elif bad=='duplicate':data['item_rows'].append(deepcopy(row))
   elif bad=='missing':data['item_rows'].remove(row)
   elif bad=='effect_duplicate':data['effects']['878']*=2
   else:data['effects']['878'][0][1][4]='2'
   raw=json.dumps(data).encode()
   # Deliberately re-pin synthetic bytes only to exercise the structural gate;
   # production pins remain literal and unchanged.
   with self.subTest(bad=bad),patch.object(Path,'read_bytes',return_value=raw),patch.object(d,'STRENGTH_SOURCE_SHA256',hashlib.sha256(raw).hexdigest()):
    with self.assertRaises(ValueError):d.configuration(material878=True)

 def test_keyword_and_real_cli_are_exclusive_before_credentials(self):
  names=('material876','material877','material878')
  for n in names:
   for v in (0,1,None,'878',878,0.0):
    with self.assertRaises(ValueError):d.configuration(**{n:v})
  for pair in itertools.combinations(names,2):
   with self.assertRaises(ValueError):d.configuration(**dict.fromkeys(pair,True))
  with self.assertRaises(ValueError):d.configuration(**dict.fromkeys(names,True))
  for kw in ({'item':878},{'query':'SELECT 1'},{'material':878}):
   with self.assertRaises(TypeError):d.configuration(**kw)
  base=['tool','--setup-doc','never-read','--output',str(d.ROOT/'var/t1267-mock-only.json')]
  extras=[['--'+x for x in pair]for pair in itertools.combinations(names,2)]+[['--material878','878'],['--query','SELECT 1']]
  for extra in extras:
   with patch.object(sys,'argv',base+extra),patch.object(d,'load_credentials')as credentials,patch.object(d,'run_fixed_query')as query,patch('sys.stderr',io.StringIO()):
    with self.assertRaises(SystemExit)as e:d.main()
    self.assertEqual(e.exception.code,2);credentials.assert_not_called();query.assert_not_called()

 def run_main(self,*,rows=None,logout=True,error=False,drift=False):
  args=['tool','--setup-doc','never-read','--output',str(d.ROOT/'var/t1267-mock-only.json'),'--material878']
  calls={};read=Path.read_bytes
  def bytes_for(path):
   calls[path]=calls.get(path,0)+1
   # Shared contract is integrated by root, not copied into this child commit.
   raw=b'synthetic shared contract for mocked hashing'if path.name=='T1266-refined-strength-shared-contract.md'and not path.exists()else read(path)
   return raw+b'drift'if drift and path==Path(d.__file__)and calls[path]>1 else raw
  with patch.object(sys,'argv',args),patch.object(d,'load_credentials',return_value={'synthetic':'private-marker'})as credentials,patch.object(d,'run_fixed_query',return_value=dict(tabular_rows=deepcopy(self.expected if rows is None else rows),console_logged_out=logout),side_effect=RuntimeError('private-marker')if error else None)as query,patch.object(d.subprocess,'check_output',return_value='mock-head\n'),patch.object(Path,'read_bytes',bytes_for),patch.object(Path,'write_text')as write,patch('sys.stdout',io.StringIO())as stdout:
   code=d.main()
  credentials.assert_called_once_with(Path('never-read'));query.assert_called_once_with({'synthetic':'private-marker'},self.query,allowed_queries=(self.query,))
  write.assert_called_once();text=write.call_args.args[0];self.assertNotIn('private-marker',text+stdout.getvalue())
  return code,json.loads(text)

 def test_main_single_fixed_query_success_and_all_close_failure_gates(self):
  code,r=self.run_main();self.assertEqual(code,0);self.assertIs(r['complete'],True)
  self.assertEqual(r['query'],self.query);self.assertEqual(r['expected_original'],self.expected);self.assertEqual(r['fields'],self.fields)
  self.assertIs(r['read_only'],True);self.assertIs(r['actual_game_server'],False)
  self.assertIn('tests/unit/test_refined_strength_configuration.py',r['source_sha256'])
  self.assertNotIn(d.REFINED_SOURCE.relative_to(d.ROOT).as_posix(),r['source_sha256'])
  for kwargs in ({'rows':self.expected[:2]},{'logout':False},{'logout':1},{'drift':True},{'error':True}):
   with self.subTest(kwargs=kwargs):
    code,r=self.run_main(**kwargs);self.assertEqual(code,1);self.assertIs(r['complete'],False)
    if kwargs.get('error'):self.assertEqual(r['error_type'],'RuntimeError')

if __name__=='__main__':unittest.main()
