"""Finite read-only checks of T1108 evidence and existing Lv38 price provider."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'gateway'))
from pet_revive_price import quote,PRICE_PROFILE
source=json.loads((OUT/'source-evidence.json').read_text())
handler=next(w for w in source['windows'] if w['label']=='bulk-handler')
asm=(OUT/'server-excerpts.txt').read_text();block=asm[asm.index(' 80df8b0:'):asm.index(' 80df950:')]
assert block.count('<XPACKET::ExtractByte()>')==1
assert block.count('<XNPC::ReviveCore(unsigned short, unsigned char)>')==1
assert 'cmp\tebx, 0x14' in block
assert '0x2ba24c' not in block and 'MakeSystemMsg' not in block
fees=[quote(38,t)['fee'] for t in range(256)]
assert quote(38,100)=={'fee':8901,'price_profile':PRICE_PROFILE}
assert max(fees)==fees[255]==22698 and min(fees)==0
result=dict(static_handler_checks={'one_NPC_extract':True,'twenty_slot_loop':True,'no_tax_load_or_comparison_in_handler':True,'no_completion_ack_in_handler':True},price_provider_sha256=hashlib.sha256((ROOT/'gateway/pet_revive_price.py').read_bytes()).hexdigest(),price_profile=PRICE_PROFILE,level=38,all_tax_u8_fees=fees,representative_two_pet=dict(tax100_each=8901,tax100_total=17802,tax50_each=4451,tax50_total=8902,tax255_each=22698,maximum_total=45396),scope='Derived from existing bounded provider; no new original-kernel execution or live fee verification')
(OUT/'finite-checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'static_handler':'PASS','provider_tax_values':256,'two_Lv38_maximum':45396,'live_actions':0}))
