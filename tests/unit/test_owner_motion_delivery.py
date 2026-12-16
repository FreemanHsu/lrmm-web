"""Synthetic delayed owner movement deliveries; no networking or game actions."""
import _paths
import copy,unittest
from types import SimpleNamespace
import test_standalone

class OwnerMotionDeliveryTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  await test_standalone.SessionTests.asyncSetUp(self)
  self.queued=[];self.b.task=self.queued.append
  self.b.latest[3].update(generation=11,motion_revision=0)
 async def asyncTearDown(self):
  for coro in self.queued:coro.close()
  await test_standalone.SessionTests.asyncTearDown(self)
 async def receive(self,target=(11,11)):
  await self.b.authoritative_update(dict(slot=3,cell=[10,10],target=list(target),budget=5,deadline=1000),100)
 def updates(self):return [e for e in self.b.events if e['type']=='update']
 async def test_same_epoch_removed_or_replaced_actor_never_receives_old_delivery(self):
  for replacement in (None,12):
   self.b.events=[];self.b.latest[3]=dict(slot=3,cell=[10,10],target=[10,10],budget=5,generation=11,motion_revision=0)
   await self.receive();previous=self.queued[-1]
   del self.b.latest[3]
   if replacement:self.b.latest[3]=dict(slot=3,generation=replacement,motion_revision=0)
   await previous
   self.assertEqual(self.updates(),[])
   if replacement:self.assertEqual(self.b.latest[3]['generation'],12)
  self.assertEqual(self.b.dropped_old_updates,2)
 async def test_newer_same_actor_motion_supersedes_delayed_old_motion(self):
  await self.receive((11,11));await self.receive((12,12))
  self.assertEqual(self.b.latest[3]['motion_revision'],2)
  await self.queued[1];await self.queued[0]
  self.assertEqual(len(self.updates()),1)
  self.assertEqual((self.updates()[0]['generation'],self.updates()[0]['motion_revision'],self.updates()[0]['target']),(11,2,[12,12]))
  self.assertEqual(self.b.dropped_old_updates,1)
 async def test_each_private_context_boundary_discards_delivery(self):
  for field in ('epoch','client','world','zone','ready','entry_generation'):
   saved=(self.b.epoch,self.b.client,self.b.world,self.b.client.zone,self.b.ready,self.b.entry_generation)
   self.b.events=[];await self.receive()
   if field=='epoch':self.b.epoch+=1
   elif field=='client':self.b.client=SimpleNamespace(zone=self.b.client.zone)
   elif field=='world':self.b.world=copy.deepcopy(self.b.world)
   elif field=='zone':self.b.client.zone=SimpleNamespace()
   elif field=='entry_generation':self.b.entry_generation+=1
   else:self.b.ready=False
   await self.queued[-1];self.assertEqual(self.updates(),[],field)
   self.b.epoch,self.b.client,self.b.world,zone,self.b.ready,self.b.entry_generation=saved;self.b.client.zone=zone
  self.assertEqual(self.b.dropped_old_updates,6)
 async def test_valid_delivery_and_unknown_slot(self):
  self.b.entry_generation=17
  await self.receive();await self.queued[-1]
  self.assertEqual([(e['type'],e['entry_generation']) for e in self.b.events
                    if e['type'] in ('wire_update','update')],[('wire_update',17),('update',17)])
  self.assertEqual(len(self.updates()),1)
  self.assertEqual((self.updates()[0]['generation'],self.updates()[0]['motion_revision']),(11,1))
  del self.b.latest[3];count=len(self.queued)
  await self.receive();self.assertEqual(len(self.queued),count)

if __name__=='__main__':unittest.main()
