"""Local-only settings. Never returned by the browser API or written to logs."""
import json,os
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'web'
RUNTIME=Path(os.environ.get('LRMM_RUNTIME',str(ROOT/'var'))).expanduser().resolve()
CONFIG=Path(os.environ.get('LRMM_CONFIG',str(ROOT/'config.local.json'))).expanduser()
HTTP_PORT=int(os.environ.get('LRMM_HTTP_PORT','18800'))
_leased_user=None
def local_config():
    try:return json.loads(CONFIG.read_text())
    except FileNotFoundError:raise ValueError('Missing config.local.json; run scripts/setup_local.py first') from None
    except json.JSONDecodeError:raise ValueError('Invalid local configuration JSON') from None
def account():
    c=local_config()
    try:
        version=float(c['version']);user=c['account'].encode('gb18030');password=c['password'].encode('gb18030');character=c['character']
    except (KeyError,TypeError,AttributeError,UnicodeError,ValueError):raise ValueError('Invalid account configuration') from None
    if not 0<len(user)<=21 or not 0<len(password)<=33 or b'\0'in user+password or not isinstance(character,str)or not character:
        raise ValueError('Invalid account configuration')
    if _leased_user is not None and user!=_leased_user:
        raise ValueError('Account changed while gateway was running')
    return version,user,password,character

@contextmanager
def gateway_lease():
    """Pin login to the account that owns this standalone process."""
    from account_lease import exclusive_gateway
    global _leased_user
    user=account()[1]
    with exclusive_gateway(user,RUNTIME):
        _leased_user=user
        try:yield
        finally:_leased_user=None
