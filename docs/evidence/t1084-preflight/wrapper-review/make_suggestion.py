from pathlib import Path
import difflib
root=Path('/Users/jun/Repos/lrmm-web')
s=(root/'var/t1084_self_cast_root.py').read_text();t=s
old="            self.report.update(root_scope=PURPOSE,root_wrapper_sha256=sha(ROOT/SELF))"
t=t.replace(old,old+"\n            self.self_cast_anchor=None; self.auto_cleanup=None")
needle="        def state(self):\n            s=super().state()\n"
replacement='''        def state(self):
            s=super().state()
            a=self.self_cast_anchor
            # Separate from explicit resync/post_resync; no new command or retry.
            closes={'/api/logout','/api/characters/cancel'}
            sent=[q for q in self.report['requests'] if q['path']==d.POSITIVE_PATH]
            if (a is not None and self.auto_cleanup is None and self.recovery is None
                    and len(sent)==1 and strict_equal(sent[0]['body'],a['request_body'])
                    and not any(q['path'] in closes|{'/api/resync'} for q in self.report['requests'])
                    and any(s[k]!=a['before'][k] for k in ('epoch','retry','phase'))):
                self.auto_cleanup=dict(closes={},accepted=False)
                self.report['cleanup_only']=True
                self.report['errors'].append(dict(type='AutomaticSelfRecoveryCleanupOnly'))
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
                r=self.auto_cleanup
                rows=m.metadata(self.journal,a['offset'],a['before']['last_event_id'],s)
                proof=recovery.auth_progress(s,rows,r['closes'],
                    start_epoch=a['before']['epoch']+1,start_retry=a['before']['retry']+1,
                    origin_close=a['origin_close'],extra_available=True,goal='online',
                    expected_map='057',expected_character=m.CHARACTER)
                r['latest_proof']=deepcopy(proof)
                observations=self.report.setdefault('automatic_cleanup_observations',[])
                observations.append(dict(epoch=s['epoch'],retry=s['retry'],phase=s['phase'],
                    last_event_id=s['last_event_id'],transport=deepcopy(s['transport']),proof=deepcopy(proof)))
                d.require(len(observations)<=2000,'Automatic cleanup polling bound exceeded')
                if proof['accepted']:
                    d.require(s['entry_generation']>a['before']['entry_generation'], 'Automatic recovery entry is not fresh')
                    self.adopt(s,proof['epoch']); self.exact(s)
                    r['accepted']=True
                self.save()
'''
assert needle in t;t=t.replace(needle,replacement)
needle="        def transition(self,before,after):"
replacement='''        def close(self):
            if not self.owned:return
            # Read-only proof completion has the existing cleanup observation
            # budget, even when the business deadline/errors have already fired.
            self.state()
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
                d.OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
            return super().close()
        def transition(self,before,after):'''
assert needle in t;t=t.replace(needle,replacement)
needle="            d.require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])\n"
t=t.replace(needle,"            d.require(not self.report.get('cleanup_only'),'Automatic recovery permits exact cleanup only')\n"+needle,1)
needle="            # Canonical unique UUID and frozen complete envelope are also checked by OwnedSession.guard."
replacement='''            if dispatch and path==d.POSITIVE_PATH:
                # Candidate anchor alone authorizes nothing: state() must also
                # see the exact sole request recorded by OwnedSession.guard.
                self.self_cast_anchor=dict(before=deepcopy(s),request_body=deepcopy(body),
                    offset=m.complete_offset(self.journal),origin_close=dict(
                        epoch=self.context['attempt'],complete=True,
                        roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            # Canonical unique UUID and frozen complete envelope are also checked by OwnedSession.guard.'''
assert needle in t;t=t.replace(needle,replacement)
out=Path('/private/tmp/t1084-wrapper-review')
(out/'suggested-wrapper.py').write_text(t)
(out/'automatic-cleanup-suggestion.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/var/t1084_self_cast_root.py',tofile='b/var/t1084_self_cast_root.py')))
compile(t,'suggested-wrapper.py','exec')
