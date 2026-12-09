"""Current-entry provenance for a narrow reported moving-owner skill gate.

A unique target plus an ordered post-write75 can bind a command. Repeated
coordinates never acknowledge another command, and no timing implies arrival.
The host owns connection/context, motion validity, collision and action guards.
"""

def pair(value):
    return (type(value) in (tuple,list) and len(value)==2
            and all(type(n)is int and 0<=n<=255 for n in value))

class OwnerMotionCommands:
    def __init__(self):
        self.sequence=0;self.epoch=None;self.entry=None;self.targets=set();self.command=None
        self.last_revision=-1;self.unknown=False

    def reset(self,epoch,entry,cell):
        if type(epoch)is not int or epoch<0 or type(entry)is not int or entry<0 or not pair(cell):
            raise ValueError('Invalid owner motion entry')
        self.epoch=epoch;self.entry=entry;self.targets={tuple(cell)};self.last_revision=-1;self.unknown=False
        return self.reserve('entry')

    def reserve(self,kind):
        if type(kind)is not str or kind not in ('entry','move','pet_move','stop','attack','other'):raise ValueError('Invalid motion kind')
        if kind=='other':self.unknown=True
        self.sequence+=1
        self.command=dict(generation=self.sequence,kind=kind,target=None,unique=False,
                          write_gate=False,written=False,revision=None,ambiguous=False)
        return self.sequence

    def prepare(self,ticket,target):
        if type(ticket)is not int or ticket!=self.sequence or not self.command or self.command['kind']!='move' or not pair(target):return False
        c=self.command;t=tuple(target);c.update(target=t,unique=t not in self.targets)
        self.targets.add(t);return True

    def gate(self,ticket):
        if type(ticket)is not int or ticket!=self.sequence or self.command is None:return False
        self.command['write_gate']=True;return True

    def sent(self,ticket):
        if type(ticket)is not int or ticket!=self.sequence or self.command is None or not self.command['write_gate']:return False
        self.command['written']=True;return True

    def fail(self,ticket):
        if type(ticket)is int and ticket==self.sequence and self.command:self.command.update(ambiguous=True,revision=None)

    def observe(self,target,revision):
        if not pair(target) or type(revision)is not int or revision<=self.last_revision:
            if self.command:self.command.update(ambiguous=True,revision=None)
            return
        self.last_revision=revision;t=tuple(target);self.targets.add(t);c=self.command
        if c is None:return
        if c['kind']=='move' and c['unique'] and c['write_gate'] and not c['ambiguous'] and c['target']==t:
            c['revision']=revision
        elif c['kind']=='move':c.update(ambiguous=True,revision=None)

    def view(self,motion):
        c=self.command
        if self.epoch is None or c is None:return None
        confirmed=(not self.unknown and type(motion)is dict and c['kind']=='move' and c['unique'] and c['write_gate']
                   and c['written'] and not c['ambiguous'] and c['revision']is not None
                   and c['revision']==motion.get('motion_revision') and pair(motion.get('target'))
                   and c['target']==tuple(motion['target']))
        return dict(epoch=self.epoch,entry_generation=self.entry,generation=self.sequence,kind=c['kind'],
                    confirmed=bool(confirmed),target=list(c['target'])if c['target']is not None else None,
                    motion_revision=c['revision']if confirmed else None)
