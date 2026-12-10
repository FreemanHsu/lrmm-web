import sys,json,gzip
sys.path[:0]=['tests/browser','gateway']
import counter_learning_assets as a
base='docs/evidence/t1114-bulk-actual03/actual/'
r=json.loads(gzip.decompress(open(base+'report.json.gz','rb').read()))
s=next(x['state']for x in r['steps']if x['step']=='bulk_before_close')
rows=[json.loads(l)for l in gzip.decompress(open(base+'packets.ndjson.gz','rb').read()).splitlines()]
print(a.entry(s,rows))
