"""Read-only pilot and balance reactions, with reconnect-safe baselines."""
import json,math,random,threading,time
from flight_events import instruments
from ship_alerts import readings
from dynamic_banter import Cue, credit_cue, credit_summary

STRESS_COOLDOWN=30*60
STRESS_THRESHOLD=130

class Engagement:
    def __init__(self,rng=None,stress_path=None):
        self.rng=rng or random.Random(); self.connection=None
        self.stress_path=stress_path;self.stress_lock=threading.Lock();self.stress_next=-math.inf
        if stress_path is not None:
            try:
                last=float(json.loads(stress_path.read_text(encoding='utf-8'))['last'])
                if math.isfinite(last):
                    remaining=max(0,min(STRESS_COOLDOWN,last+STRESS_COOLDOWN-time.time()))
                    if remaining:self.stress_next=time.monotonic()+remaining
            except (OSError,ValueError,TypeError,KeyError):pass
        self.reset()
    def _save_stress(self):
        # Called under the lock, only when a commentary slot is consumed.
        if self.stress_path is not None:
            try:
                tmp=self.stress_path.with_suffix('.tmp')
                tmp.write_text(json.dumps({'last':time.time()}),encoding='utf-8')
                tmp.replace(self.stress_path)
            except OSError:pass
    def stress_ready(self,now):
        with self.stress_lock:return now>=self.stress_next
    def reserve_stress(self,now):
        with self.stress_lock:
            if now<self.stress_next:return False
            self.stress_next=now+STRESS_COOLDOWN;self._save_stress()
            return True
    def mark_stress_spoken(self,now=None):
        # Extend from actual speech as well so model/playback latency cannot
        # shorten the interval between audible comments.
        now=time.monotonic() if now is None else now
        with self.stress_lock:
            self.stress_next=max(self.stress_next,now+STRESS_COOLDOWN)
            self._save_stress()
    def reset(self):
        self.balance=None; self.gain=0; self.changed=0; self.started=0; self.low=None; self.stress=None; self.stressed=False; self.pending={}; self.next_line=0
    def update(self,frame,cfg,ready=True,professional=False,now=None,connection=None):
        now=time.monotonic() if now is None else now
        if not frame or connection!=self.connection:
            self.reset(); self.connection=connection
        bpm,_=instruments(frame); hp=readings(frame)[1]['Pilot']
        raw=frame.get('actor',{}).get('state',{}).get('uec_balance')
        if isinstance(raw,str) and raw.isascii() and raw.isdigit() and len(raw)<=19:raw=int(raw)
        if not cfg.get('engage_profit',True) or type(raw) is not int or not 0<=raw<2**63:
            self.balance=None;self.gain=0;self.pending.pop('profit',None)
        else:
            if self.balance is not None and raw>self.balance:
                if not self.gain:self.started=now
                self.gain+=raw-self.balance;self.changed=now
            self.balance=raw
            if self.gain and (now-self.changed>=2 or now-self.started>=8):
                amount=self.gain;self.gain=0
                if amount>=1000:
                    old=self.pending.get('profit');amount+=old[2] if old else 0
                    self.pending['profit']=(now+60,None,amount)
        if not cfg.get('engage_stress',True) or bpm is None:
            self.stress=None;self.stressed=False;self.pending.pop('stress',None)
        elif bpm<110:
            self.stress=None;self.stressed=False;self.pending.pop('stress',None)
        elif bpm>=STRESS_THRESHOLD and not self.stressed:
            if self.stress is None:self.stress=now
            if now-self.stress>=8 and self.stress_ready(now):
                self.stressed=True;self.pending['stress']=(now+20,bpm,0)
        elif not self.stressed:self.stress=None
        if not cfg.get('engage_recovery',True) or hp is None or hp<=0:
            self.low=None;self.pending.pop('recovery',None)
        elif hp<=.85:
            self.low=hp if self.low is None else min(self.low,hp);self.pending.pop('recovery',None)
        elif self.low is not None and hp>=.95 and hp-self.low>=.10:
            self.low=None;self.pending['recovery']=(now+45,hp,0)
        for k,v in list(self.pending.items()):
            if now>v[0]:del self.pending[k]
        if not ready or now<self.next_line or (hp is not None and hp<=.3):return
        for k in ('recovery','stress','profit'):
            if k not in self.pending:continue
            _,value,amount=self.pending.pop(k)
            if k=='stress' and (bpm is None or bpm<STRESS_THRESHOLD or not self.reserve_stress(now)):continue
            self.next_line=now+45
            if k=='recovery':
                base=f'Pilot health restored to {hp:.0%}.'; lines=['Good. I prefer to finish a watch with the crew I started with.',"That's better. I was keeping your chair warm."]
            elif k=='stress':
                if not professional and cfg.get('roast_banter',True):
                    return k,Cue('stress',{'pilot_heart_rate':round(bpm,1)})
                return k,f'Pilot heart rate elevated, {bpm:.0f} beats per minute.'
            else:
                cue=credit_cue('profit',amount)
                return ('profit_big' if amount>=100000 else 'profit',credit_summary(cue) if professional or not cfg.get('roast_banter',True) else cue)
            return k,base+('' if professional else ' '+self.rng.choice(lines))
