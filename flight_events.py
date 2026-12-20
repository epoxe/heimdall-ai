"""Local flight commentary. Never sends control input."""
import math,random,re,time
from ship_alerts import dashboard,readings
from ship_personality import reaction, classify
from dynamic_banter import Cue, context

def instruments(frame):
    ship=frame.get('vehicle',{}).get('state',{})
    bpm=frame.get('actor',{}).get('vitals',{}).get('heart_rate')
    g=ship.get('flight',{}).get('instruments',{}).get('g_meter',{}).get('current')
    def valid(x):return type(x) in (int,float) and math.isfinite(x)
    return (bpm if valid(bpm) and 0<=bpm<=999 else None,g if valid(g) and abs(g)<1000 else None)

def panel(frame):
    shield,hull,hp,money=dashboard(frame)
    bpm,g=instruments(frame)
    return shield,hull,hp,('—' if bpm is None else f'{bpm:.0f} BPM'),('—' if g is None else f'{g:.1f} G'),money

def report(frame):
    bpm,g=instruments(frame)
    return ('Pilot heart rate unavailable.' if bpm is None else f'Pilot heart rate {bpm:.0f} beats per minute.')+' '+('G meter unavailable.' if g is None else f'Current load {g:.1f} gees.')

class Flight:
    def __init__(self,rng=None,threshold=None):
        self.rng=rng or random.Random();self.threshold=threshold or (lambda:5.)
        self.ship=None;self.candidate=None;self.since=0;self.high=False
        self.pull=None;self.peak=0.;self.next_line=0.;self.last=None
        self.pending=None;self.quiet_until=0;self.peak_ship=None
        self.board_pending=None;self.absent_since=None;self.last_board=None
    def update(self,frame,allowed=True,danger=False,professional=False,now=None,roast=True):
        now=time.monotonic() if now is None else now
        state,values=readings(frame)
        ident=state.get('name') or state.get('class_name')
        if danger:self.quiet_until=now+15
        if not state:
            self.candidate=self.pending=self.pull=self.board_pending=None;self.high=False
            if frame.get('actor',{}).get('state'):
                if self.absent_since is None:self.absent_since=now
                if now-self.absent_since>=12:self.ship=None
            else:self.absent_since=None
            return
        self.absent_since=None
        if ident and ident!=self.peak_ship:
            self.peak=0.;self.peak_ship=ident
        if ident!=self.candidate:
            self.candidate=ident;self.since=now;self.pull=None;self.high=False;self.pending=None;self.board_pending=None
        if ident and ident!=self.ship and now-self.since>=1.5:
            self.ship=ident
            if classify(state):self.board_pending=(now+45,dict(state))
        _,g=instruments(frame)
        if g is None or abs(g)<3.5:
            self.high=False;self.pull=None
            # Keep a completed maneuver pending briefly for a quiet playback window.
        elif abs(g)>=self.threshold():
            self.peak=max(self.peak,abs(g))
            if self.pull is None:self.pull=now
            if not self.high and now-self.pull>=.4:
                self.high=True;self.pending=('pull',now+12,abs(g))
        elif not self.high:self.pull=None
        if g is not None:self.peak=max(self.peak,abs(g))
        if self.board_pending:
            if now>self.board_pending[0]:self.board_pending=None
            elif allowed and not danger and not self.high and not self.pending and now>=self.quiet_until and not any(values[k] is not None and values[k]<=.3 for k in ('Hull','Pilot')):
                _,board=self.board_pending;self.board_pending=None
                self.last_board=reaction(board,self.rng,professional,self.last_board,roast)
                if self.last_board:
                    return 'ship',self.last_board
        if not self.pending:return
        kind,until,model=self.pending
        if kind=='pull' and g is not None and self.high:
            model=max(model,abs(g));self.pending=(kind,until,model)
        if now>until or now<self.quiet_until or now<self.next_line or any(values[k] is not None and values[k]<=.3 for k in ('Hull','Pilot')):
            self.pending=None;return
        if not allowed:return
        self.pending=None

        if kind=='pull':
            if professional or not roast:
                self.last=f'High acceleration. {model:.1f} gees.'
            else:
                self.last=Cue('pull',dict(context(frame),measured_peak_g=round(model,1),maneuver_active=self.high))
        self.next_line=now+90
        return kind,self.last

def link_status(frame):
    if 'vehicle' not in frame:return 'LIVE | PILOT ONLY' if frame else 'WAITING'
    if not frame['vehicle'].get('state'):return 'LIVE | NO SHIP STATE'
    shield,hull=dashboard(frame)[:2]
    return 'LIVE | PARTIAL SHIP' if '—' in (shield,hull) else 'LIVE | SHIP'

def diagnose(frame,receiver):
    state,values=readings(frame)
    lines=[link_status(frame)]
    if receiver.missing_fields:lines.append('Schema missing '+', '.join(receiver.missing_fields))
    if not state:
        lines.append('No recent ship state.' if receiver.seen_state else 'No ship state received this connection.')
        lines.append('Check from the pilot seat with ship power on.')
    else:
        lines.append('Model '+str(state.get('class_name','unknown')))
        for key,raw in [('Shields',state.get('shields',{}).get('level')),('Hull',state.get('health'))]:
            lines.append(key+' '+('missing' if raw is None else 'invalid '+str(raw)[:32] if values[key] is None else f'{values[key]:.0%}'))
        lines.append('G meter '+('missing or invalid' if instruments(frame)[1] is None else 'received'))
    return ' | '.join(lines)
