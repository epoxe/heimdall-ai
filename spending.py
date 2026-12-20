"""Local, balance-based spending commentary; no game actions."""
import time
from dynamic_banter import credit_cue, credit_summary
class Spending:
    def __init__(self,rng=None):
        self.reset();self.next_line=0
    def reset(self):
        self.balance=None;self.pending=0;self.changed=0;self.started=0;self.connection=None
    def update(self,frame,enabled=True,ready=True,professional=False,now=None,connection=None,roast=True):
        now=time.monotonic() if now is None else now
        raw=frame.get('actor',{}).get('state',{}).get('uec_balance')
        if isinstance(raw,str) and raw.isascii() and raw.isdigit() and len(raw)<=19:raw=int(raw)
        if not enabled or type(raw) is not int or not 0<=raw<2**63:
            self.reset();return
        if self.balance is None or self.connection!=connection:
            self.reset();self.balance=raw;self.connection=connection;return
        delta=self.balance-raw;self.balance=raw
        if delta>0:
            if not self.pending:self.started=now
            self.pending+=delta;self.changed=now
        if not self.pending:return
        if now-self.changed>60:self.pending=0;return
        if not ready or now<self.next_line or (now-self.changed<2 and now-self.started<8):return
        amount=self.pending;self.pending=0;self.next_line=now+15
        cue=credit_cue('spend',amount)
        return ('spend_big' if amount>=250000 else 'spend',credit_summary(cue) if professional or not roast else cue)
