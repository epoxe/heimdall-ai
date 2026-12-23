"""Mission announcements from the official 5.0.4 tracked-contract fields."""
import random
import re
from dataclasses import dataclass

PROGRESS = (
    "That objective moved. The contract is still open.",
    "Count went up. Stay on the work that is left.",
    "One objective is done. The rest of the contract is not.",
    "Progress is on the board. Finish what is still open.",
)

def clean(value, limit=240):
    if not isinstance(value,str):return ''
    return ' '.join(value.split())[:limit].strip()

def sentence(text):
    return text if text.endswith(('.', '!', '?')) else text+'.'

def objective_text(value):
    # Convert HUD progress fractions to conversational speech.
    return re.sub(r'(?<![\w/])(\d+)\s*/\s*(\d+)(?![\w/])',r'\1 of \2',clean(value))

@dataclass(frozen=True)
class Contract:
    identity: tuple
    title: str
    giver: str
    objective: str
    counts: tuple | None

    @classmethod
    def from_details(cls, d):
        cid, title, giver = (clean(d.get(k),120) for k in ('contract_id','title','giver_name'))
        objective=d.get('current_objective')
        objective=objective_text(objective.get('text')) if isinstance(objective,dict) else ''
        done,total=d.get('objectives_completed'),d.get('objectives_total')
        counts=(done,total) if type(done) is int and type(total) is int and 0<=done<=total and total>0 else None
        if not (cid or title or objective or counts):return None
        identity=('id',cid) if cid else ('title',title) if title else ('anonymous',)
        return cls(identity,title,giver,objective,counts)

    @property
    def complete(self):
        return self.counts is not None and self.counts[0]==self.counts[1]

class Missions:
    """Coalesce rapid HUD changes; do not infer completion from an untrack or disconnect."""
    def __init__(self,rng=None):
        self.rng=rng or random.Random()
        self.active=None; self.connection=None; self.last_frame=None
        self.available=False; self.pending=None; self.completion=None
        self.last_spoken=-1e9; self.last_completed_contract=None
        self.rebaseline=False; self.completed=False

    def observe(self,frame,connection,now,enabled=True):
        if not enabled:self.pending=None;self.completion=None
        if connection!=self.connection:
            self.connection=connection;self.rebaseline=True
            self.pending=None;self.completion=None
        game=frame.get('game',{}).get('state')
        if game in ('GAME_STATE_FRONT_END','GAME_STATE_LOADING'):
            self.active=None;self.pending=None;self.completion=None;self.completed=False
            self.available=False;self.last_frame=None;return
        actor=frame.get('actor',{}).get('state')
        self.available=isinstance(actor,dict) and bool(actor)
        if not self.available:
            if self.last_frame is not None and now-self.last_frame>=3:
                self.rebaseline=True;self.pending=None
            return
        self.last_frame=now
        wrapper=actor.get('tracked_contract')
        if wrapper is None:
            # Explicitly no tracked contract; a verified completion may still be announced.
            self.active=None; self.pending=None;self.rebaseline=False;self.completed=False
            return
        details=wrapper.get('details') if isinstance(wrapper,dict) else None
        if not isinstance(details,dict):
            # Revision details can arrive after the revision changes. Never substitute
            # an older objective or progress count for the unseen revision.
            self.available=False;return
        current=Contract.from_details(details)
        if current is None:
            self.available=False;return
        previous=self.active
        self.active=current
        new=previous is None or previous.identity!=current.identity
        if new:self.completed=current.complete
        if not enabled:
            self.completed=self.completed or current.complete
            self.pending=None;self.completion=None;self.rebaseline=False;return
        if new:
            self.pending=('tracked',now+60,now,current)
        elif not self.rebaseline:
            a,b=previous.counts,current.counts
            # A count increase to the reported total confirms visible objectives,
            # not a payout or server-side completion of the entire contract.
            if not self.completed and b and a and not previous.complete and current.complete and b[0]>a[0]:
                self.completed=True
                self.completion=(now+90,current);self.pending=None
            elif (current.objective and previous.objective!=current.objective) or (b and b!=a):
                kind='tracked' if self.pending and self.pending[0]=='tracked' else 'progress'
                if kind=='progress' and not (a and b and b[0]>a[0]):
                    kind='update' if not (self.pending and self.pending[0]=='progress') else 'progress'
                due=now if kind=='tracked' else max(now+1,self.last_spoken+4)
                self.pending=(kind,now+60,due,current)
            elif self.pending:
                # Keep any queued briefing aligned with the latest title/detail.
                kind,until,due,_=self.pending
                self.pending=(kind,until,due,current)
        elif current.complete:self.completed=True
        self.rebaseline=False

    def take(self,now,professional=False,enabled=True):
        if not enabled:
            self.pending=None;self.completion=None;return None
        if self.completion and self.completion[0]<now:self.completion=None
        if self.pending and self.pending[1]<now:self.pending=None
        if not self.available:return None
        if self.completion:
            _,current=self.completion;self.completion=None;self.last_spoken=now;self.last_completed_contract=current
            return 'All tracked objectives completed for '+(current.title or 'the mission')+'. '+('Excellent work.' if professional else 'The reported objectives are done. Leave the story until we are parked.')
        if not self.pending or now<self.pending[2]:return None
        kind,_,_,current=self.pending;self.pending=None;self.last_spoken=now
        parts=[sentence(('Mission tracked: '+(current.title or 'Unnamed contract')) if kind=='tracked' else 'Mission update: '+(current.title or 'Tracked contract'))]
        if kind=='tracked' and current.giver:parts.append(sentence('Contract from '+current.giver))
        if current.objective:parts.append(sentence('Current objective: '+current.objective))
        elif kind=='tracked':parts.append('Current objective not yet reported by telemetry.')
        if current.counts:parts.append(f'{current.counts[0]} of {current.counts[1]} visible objectives completed.')
        if kind=='progress' and not professional:parts.append(self.rng.choice(PROGRESS))
        return ' '.join(parts)
