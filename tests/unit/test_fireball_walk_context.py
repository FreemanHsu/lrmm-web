"""Actual shared driver predicate: vitals revisions are not actor identity."""
import _paths
import ast
import subprocess
import unittest

class WalkContextTests(unittest.TestCase):
    def test_vitals_and_collision_allow_context_but_topology_changes_do_not(self):
        tree=ast.parse((_paths.ROOT/'tests/browser/test_fireball_live.py').read_text())
        expression=next(n.value.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='same_context' for t in n.targets))
        setup='''const assert=require('node:assert/strict');
const player={serverSlot:0,generation:0},pet={serverSlot:1,generation:1};
const w={liveWorld:{},sim:{player,pets:[pet]},nav:{flags:{}},live:{ready:true,epoch:1,generation:2,ownerRevision:23,ownerPets:{'0:0':{resource:543,variant:0}},collision:{current:{}}}};
global.worldPreview=w;global.window={__ownedPartyContext:{world:w.liveWorld,sim:w.sim,nav:w.nav,flags:{},collision:{},epoch:1,stream:2,owner:18,actors:[{actor:player,slot:0,generation:0,resource:null,variant:null},{actor:pet,slot:1,generation:1,resource:543,variant:0}]}};
'''
        assertions='''assert.equal(check(),true);
w.live.ownerPets['0:0'].variant=1;assert.equal(check(),false);w.live.ownerPets['0:0'].variant=0;
w.live.ownerPets['0:0'].resource=544;assert.equal(check(),false);w.live.ownerPets['0:0'].resource=543;
pet.generation=2;assert.equal(check(),false);pet.generation=1;
w.sim.pets=[{...pet}];assert.equal(check(),false);w.sim.pets=[pet];
w.live.epoch=2;assert.equal(check(),false);w.live.epoch=1;
window.__ownedPartyContext.flags=w.nav.flags;window.__ownedPartyContext.collision=w.live.collision.current;assert.equal(check(),false);
'''
        subprocess.run(['node','-e',setup+'const check=('+expression+');\n'+assertions],check=True,capture_output=True,text=True)
