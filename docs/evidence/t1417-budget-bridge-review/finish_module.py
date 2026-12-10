from pathlib import Path
root=Path(__file__).resolve().parents[2]
addition='''def frozen_support(report):
    """Bind completed root audit/release and original archive, not mutable live paths."""
    import tarfile
    directory=ROOT/'docs/evidence/t1411-prepare-partial01'
    pins={'root-partial-audit.json':'f9d4d35c2a2cdc709ae11c3b49d32b6477053fb9776cd083e11b1c90c271b00b',
          't1411-prepare_pets01-lease.json':'0bff6ead07ed0117546a73ff73a53e193fa7db2b71ce49a7ccaedd4a95182c24',
          'source-sha256.json':'41b07bd75bdf56bdf35a9b4985e39d5c7d26d09a948a897ed91e2bf0d9801602',
          'execution-sources.tar.gz':'4fa76a16f8e1f415fdab842a2ea57f2ab780630f787099b119a1a2636a60dfc9'}
    for name,digest in pins.items():
        path=directory/name;require(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024*1024,'Regular bounded archived proof')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Frozen support SHA changed')
    audit=json.loads((directory/'root-partial-audit.json').read_text());lease=json.loads((directory/'t1411-prepare_pets01-lease.json').read_text());sources=json.loads((directory/'source-sha256.json').read_text())
    require(audit['status']=='root_partial_summon_verified_original_run_failed' and lease['status']=='released' and audit['source_count']==570,'Audited released original partial only')
    for item in (audit,lease):require(item['report_sha256']==REPORT_SHA and item['raw_sha256']==RAW_SHA and item['offline_epoch']==863 and item['normal_close_verified']is True and item['native_started']is False,'Support original binding')
    require(lease['audit_sha256']==pins['root-partial-audit.json'] and lease['completed_summons']==1 and lease['remaining_summons']==2,'No replay original summon')
    require(audit['remaining_summons']==[dict(pocket_slot=6,active_slot=1,resource=2035),dict(pocket_slot=7,active_slot=2,resource=2034)],'Exact two remaining original sources')
    require(equal(sources,report['source_sha256']) and len(sources)==570,'Original full source map')
    with tarfile.open(directory/'execution-sources.tar.gz','r:gz') as tf:
        members=tf.getmembers();require(len(members)==570 and len({m.name for m in members})==570 and {m.name for m in members}==set(sources) and sum(m.size for m in members)<=128*1024*1024,'Complete bounded original570 source archive')
        for m in members:
            require(m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'Regular original source member')
            require(hashlib.sha256(tf.extractfile(m).read()).hexdigest()==sources[m.name],'Original source member SHA changed')
    return dict(pins=pins,source_count=570,lease_released=True,archive_members_verified=True)


'''
for name in ('build.py','partial_assets.py'):
 p=root/'var/t1417'/name;s=p.read_text().replace('replay_zero=False','replay_active0_permitted=False')
 s=s.replace('def load_reference():',addition+'def load_reference():')
 s=s.replace("    return reference_bytes((d/'report.json').read_bytes(),(d/'packets.ndjson').read_bytes())", "    data=(d/'report.json').read_bytes();result=reference_bytes(data,(d/'packets.ndjson').read_bytes())\n    result['evidence']['frozen_support']=frozen_support(json.loads(data))\n    return result")
 s=s.replace("    result=compare_entries(ref['before']", "    require(type(intervals)is list and len(intervals)==2 and intervals[0]['start']==ref['evidence']['observed_start_utc'] and intervals[0]['end']==ref['evidence']['observed_end_utc'],'Actual original online envelope then one new fresh interval')\n    result=compare_entries(ref['before']")
 p.write_text(s)
