"""Three Chrome contexts on the isolated v010 E2E server. Zero time credit."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.integration import audit
from tests.integration.coverage.browser import Round, settlements
from server.acceptance.v010.high.common import launch, levels, safe, ui, world
from server.acceptance.v010.high.verify_set import digest
from server.acceptance.v010.web_audit import web_audit


def query(sql, manifest):
    d = ROOT/'var/s1/e2e'
    assert d.resolve()==d and (d/'data/postmaster.pid').read_text().splitlines()[1]==str(d/'data')
    assert re.fullmatch('[0-9a-f]{64}', manifest)
    statement = f"""
    BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
    SET LOCAL search_path = pg_catalog,public;
    SELECT 1/((current_database()='lrmm_s1_e2e' AND current_user='lrmm_s1' AND inet_client_addr() IS NULL
      AND current_setting('data_directory')='{d}/data' AND current_setting('listen_addresses')=''
      AND current_setting('unix_socket_directories')='{d}/socket'
      AND (SELECT data::json->>'manifest' FROM rule_revisions ORDER BY version DESC LIMIT 1)='{manifest}')::int);
    {sql};
    COMMIT;
    """
    result = subprocess.run(['/opt/homebrew/opt/postgresql@17/bin/psql','-XqAtw','-v','ON_ERROR_STOP=1',
        '-h',d/'socket','-p','55437','-U','lrmm_s1','-d','lrmm_s1_e2e','-f','-'],input=statement,
        env={'PATH':'/usr/bin:/bin','PGOPTIONS':'-c default_transaction_read_only=on'},text=True,
        capture_output=True,check=True,timeout=30)
    head,*rows = result.stdout.splitlines()
    assert head=='1'
    return list(map(json.loads,rows))


def run(browser, accounts, package):
    pages = [world.page(browser) for _ in accounts]
    assert len({p.context for p in pages})==3
    for p in pages:
        p.on('dialog',lambda d:d.accept())
    book = json.loads((ROOT/'server/content/v010.json').read_bytes())
    curve = web_audit.curve(ROOT/'server/internal/combat/catalog.go')
    assert query('SELECT 1',book['id'])==[1]
    sample = Round(pages,accounts,1)
    sample.upper()
    assert {r['id']:r for r in settlements(sample.ids)}==sample.deaths
    assert sorted((d['shares'][0]['species'],len(d['shares'])) for d in sample.deaths.values())==[
        (1911,2),(1911,2),(2035,1),(2035,2)]
    rows = audit.accounts(sample.ids)
    audit.check(rows)
    assert sum(r['kills'] for r in rows.values())==4
    result = []
    for p,cid,quest in zip(pages,sample.ids,[306,306,307]):
        snap = world.reset(p)
        hero = snap['world']['player']
        assert hero['id']==cid and rows[cid]['grants'].count('quest:'+str(quest))==1
        proof = web_audit.capture(snap,book,curve)
        verified = web_audit.verify(proof,query(web_audit.query_sql(proof),book['id']))
        result.append(dict(level=hero['level'],quests=[quest],ledger=verified))
    for p in pages:
        ui.logout(p)
    (ui.ART/'party.json').write_text(json.dumps(dict(
        package=package,events=world.events,deaths=list(sample.deaths.values())),ensure_ascii=False)+'\n')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('credentials',type=Path)
    parser.add_argument('package',type=Path)
    args = parser.parse_args()
    assert ROOT==Path.cwd() and args.package==args.package.resolve()
    assert digest(args.package/'lrmm')==digest(ROOT/'var/s1/lrmm')
    subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=args.package,check=True,stdout=subprocess.DEVNULL)
    package = digest(args.package/'SHA256SUMS')
    accounts = levels.private_accounts(args.credentials)
    names = {k:(r['account'],r['password']) for k,r in zip('ABC',accounts)}
    launch(lambda b:run(b,accounts,package),names,'party')


if __name__=='__main__':
    safe(main)
