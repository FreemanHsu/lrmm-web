"""Static client table reader."""
import json
from pathlib import Path

TABLE=bytes(json.loads((Path(__file__).parent/'cipher-table.json').read_text()))

def crypt(body,nonce,mix):
 return bytes(v^TABLE[511-2*(i&255)]^TABLE[2*nonce+1]^mix for i,v in enumerate(body))
