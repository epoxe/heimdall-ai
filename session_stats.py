"""Local, in-memory statistics from the current launch's observed SDK stream."""
import math
import re
import threading
import time
from missions import Contract

MAX_GAP=3.
IN_GAME=(3,'GAME_STATE_IN_GAME')
NOT_PLAYING=(1,2,'GAME_STATE_FRONT_END','GAME_STATE_LOADING')

def balance_value(raw):
    if isinstance(raw,str) and raw.isascii() and raw.isdigit() and len(raw)<=19:raw=int(raw)
    return raw if type(raw) is int and 0<=raw<2**63 else None

def ship_flown(actor,vehicle):
    if actor.get('crew_role') not in (1,'ACTOR_CREW_ROLE_PILOT'):return None
    if vehicle.get('type') not in (1,'VEHICLE_TYPE_SPACESHIP'):return None
    f=vehicle.get('flight',{});i=f.get('instruments',{});landed=f.get('state',{}).get('is_landed')
    speed=i.get('speed');travel=vehicle.get('quantum_travel',{}).get('state') in (4,'QUANTUM_TRAVEL_STATE_TRAVELING')
    flying=travel or landed is False or (landed is None and type(speed) in (int,float) and math.isfinite(speed) and speed>1)
    if not flying:return None
    # SDK exposes model/name, not a unique hull identifier.
    model=vehicle.get('class_name') or vehicle.get('name')
    if not isinstance(model,str) or not model.strip():return None
    return model.strip(),str(vehicle.get('name') or model).strip()

OPERATOR_ACTIVITIES = {7:'Mining',11:'Salvage',3:'Combat',4:'Turret',9:'Refueling',2:'Flight'}
OPERATOR_ACTIVITY_NAMES = {'ACTOR_OPERATOR_MODE_'+activity.upper():activity for activity in OPERATOR_ACTIVITIES.values()}

def activity_key(actor,vehicle):
    mode=actor.get('operator_mode')
    if type(mode) is int:
        activity=OPERATOR_ACTIVITIES.get(mode)
    elif isinstance(mode,str):
        activity=OPERATOR_ACTIVITY_NAMES.get(mode)
    else:
        activity=None
    if vehicle.get('quantum_travel',{}).get('state') in (4,'QUANTUM_TRAVEL_STATE_TRAVELING'):
        activity='Quantum travel'
    ship=vehicle.get('name') or vehicle.get('class_name')
    if not ship:
        ship='On foot or unknown'
    return ((str(actor.get('player_name') or 'Unknown pilot')+' · '+str(ship))[:160],activity or ('Flight' if ship_flown(actor,vehicle) else 'Other or unknown'))

def duration(seconds):
    n=max(0,int(seconds));h,m=divmod(n//60,60);s=n%60
    return f'{h} h {m:02d} m {s:02d} s'

def spoken_duration(seconds):
    n=max(0,int(seconds));h,m=divmod(n//60,60);s=n%60
    return ', '.join(f'{v} {unit}' + ('' if v==1 else 's') for v,unit in ((h,'hour'),(m,'minute'),(s,'second')) if v) or 'zero seconds'

def is_session_query(text):
    s=' '.join(re.findall(r'[a-z0-9]+',str(text).casefold()))
    s=re.sub(r'^(?:hey )?(?:heimdall |heim doll |computer )?','',s)
    s=re.sub(r'^(?:(?:can|could|would) you )?(?:please )?(?:give me |show me |read me |tell me |do )?(?:a |the |my |our )?','',s)
    return s in ('session summary','session report','session stats','session statistics','session recap','summary of this session','summary of my session','summarize session','summarize this session','summarize my session','how long have i played this session','how much have i made this session','how many ships have i flown this session','how many missions have i completed this session') or s.startswith(('session summary since start','session report since start','session summary since startup','session summary since we started'))

class SessionStats:
    def __init__(self):
        self.lock=threading.RLock()
        self.play_seconds=0.;self.seen_game=False
        self.ships={};self.completed={}
        self.gained=0;self.lost=0
        self.first_balance=None;self.last_balance=None;self.previous_balance=None
        self.player=None;self.mixed_players=False;self.balance_gap_changes=0
        self.previous_contract=None;self.previous_time=None;self.connection=None
        self.completed_details={};self.economy={};self.previous_activity=None
    def break_continuity(self):
        with self.lock:
            self.previous_time=None;self.previous_balance=None;self.previous_contract=None;self.previous_activity=None
    def observe(self,frame,connection,now=None):
        now=time.monotonic() if now is None else now
        with self.lock:
            if connection!=self.connection:
                self.break_continuity();self.connection=connection
            a=frame.get('actor',{}).get('state',{})
            v=frame.get('vehicle',{}).get('state',{})
            game=frame.get('game',{}).get('state')
            active=game in IN_GAME or (game not in NOT_PLAYING and bool(a.get('player_name') or a.get('location') or v))
            if not active:
                self.break_continuity();return
            self.seen_game=True
            elapsed=0
            if self.previous_time is not None:
                dt=now-self.previous_time
                if 0<=dt<=MAX_GAP:
                    elapsed=dt
                    self.play_seconds+=dt
                else:self.break_continuity()
            self.previous_time=now
            name=a.get('player_name')
            if isinstance(name,str) and name.strip():
                if self.player and name!=self.player:
                    self.previous_balance=None;self.previous_contract=None;self.previous_activity=None
                    self.mixed_players=True;self.last_balance=None
                self.player=name
            ship=ship_flown(a,v)
            if ship:
                model,name=ship
                self.ships[model]=name
            activity=activity_key(a,v)
            if activity==self.previous_activity:
                entry=self.economy.setdefault(activity,{'seconds':0.,'gained':0,'lost':0})
                entry['seconds']+=elapsed
            else:
                entry=None
            bal=balance_value(a.get('uec_balance'))
            if bal is None:self.previous_balance=None
            else:
                if self.first_balance is None:self.first_balance=bal
                if self.previous_balance is not None:
                    delta=bal-self.previous_balance
                    self.gained+=max(0,delta);self.lost+=max(0,-delta)
                    if delta:
                        bucket=entry if entry is not None else self.economy.setdefault(('Unattributed','Context changed'),{'seconds':0.,'gained':0,'lost':0})
                        bucket['gained']+=max(0,delta);bucket['lost']+=max(0,-delta)
                elif self.last_balance is not None and bal!=self.last_balance:
                    self.balance_gap_changes+=1
                self.previous_balance=self.last_balance=bal
            wrapper=a.get('tracked_contract');details=wrapper.get('details') if isinstance(wrapper,dict) else None
            contract=Contract.from_details(details) if isinstance(details,dict) else None
            old=self.previous_contract
            if contract and old and contract.identity==old.identity and contract.identity[0]=='id' and contract.counts and old.counts and not old.complete and contract.complete and contract.counts[0]>old.counts[0]:
                key=contract.identity
                title=contract.title or 'Unnamed contract'
                self.completed.setdefault(key,title)
                owner=a.get('player_name')
                if isinstance(owner,str) and owner.strip():
                    self.completed_details.setdefault((owner, str(key[1])), (str(key[1]), owner, title, v.get('class_name') or v.get('name')))
            self.previous_contract=contract
            self.previous_activity=activity

    def relationship_missions(self):
        with self.lock:
            return list(self.completed_details.values())

    def economy_report(self):
        with self.lock:
            rows=[(k,dict(v)) for k,v in self.economy.items()]
            seen=self.seen_game
            gained,lost=self.gained,self.lost
            seconds=self.play_seconds
            gaps=self.balance_gap_changes
            mixed=self.mixed_players
        if not seen:
            return 'No gameplay telemetry has been received this session.', ''
        lines=['ECONOMY REPORT // SINCE HEIMDALL LAUNCH',
               f'Observed balance changes: +{gained:,} / -{lost:,} aUEC. Net: {gained-lost:+,} aUEC.',
               'A balance change is associated with the observed activity at that moment. Payouts can arrive later and the SDK gives no transaction category.']
        if gaps:
            lines.append(f'{gaps} balance changes across telemetry gaps excluded.')
        if mixed:
            lines.append('Multiple pilots were observed. Activity buckets are separated by pilot.')
        if seconds>=60:
            lines.append(f'Session observed net per gameplay hour: {(gained-lost)*3600/seconds:+,.0f} aUEC.')
        for (ship,activity), entry in sorted(rows,key=lambda row:(-row[1]['seconds'], row[0])):
            if not any(entry.values()):
                continue
            net=entry['gained']-entry['lost']
            rate=f' | {net*3600/entry["seconds"]:+,.0f} aUEC/h' if entry['seconds']>=60 else ''
            lines.append(f'{ship} / {activity} | {duration(entry["seconds"])} | +{entry["gained"]:,} / -{entry["lost"]:,} aUEC | net {net:+,}{rate}')
        return f'Observed session net is {gained-lost:,} credits. The breakdown by ship and activity is in the terminal.', '\n'.join(lines)

    def snapshot(self):
        with self.lock:
            net=self.gained-self.lost
            start_net=self.last_balance-self.first_balance if self.first_balance is not None and self.last_balance is not None and not self.mixed_players else None
            return {'seconds':self.play_seconds,'seen_game':self.seen_game,'ships':list(self.ships.items()),'missions':list(self.completed.values()),'gained':self.gained,'lost':self.lost,'net':net,'start_balance':self.first_balance,'current_balance':self.last_balance,'balance_net':start_net,'gap_changes':self.balance_gap_changes,'mixed_players':self.mixed_players}
    def report(self):
        d=self.snapshot()
        if not d['seen_game']:
            return 'SESSION SUMMARY // No gameplay telemetry received since Heimdall started.', 'No gameplay telemetry has been received this session, Captain.'
        ships=d['ships']; missions=d['missions'];net=d['net']
        lines=['SESSION SUMMARY // SINCE HEIMDALL LAUNCH',f'Time played: {duration(d["seconds"])}',f'Ships flown (distinct models): {len(ships)}',f'Missions with all tracked objectives completed: {len(missions)}']
        if ships:lines.append('Ships: '+', '.join(name if name==model else f'{name} ({model})' for model,name in ships))
        if missions:lines.append('Completed objectives: '+', '.join(missions))
        spoken=f'Since startup, you have played for {spoken_duration(d["seconds"])} and flown {len(ships)} distinct ship models. {len(missions)} tracked missions had all visible objectives completed.'
        if d['start_balance'] is None:
            lines.append('aUEC: balance telemetry unavailable.')
            spoken+=' Credit balance telemetry is unavailable.'
        else:
            lines.extend([f'aUEC gained (observed): +{d["gained"]:,}',f'aUEC lost/spent (observed): -{d["lost"]:,}',f'Observed net: {net:+,} aUEC'])
            if d['balance_net'] is not None:
                lines.extend([f'Starting balance: {d["start_balance"]:,} aUEC',f'Latest balance: {d["current_balance"]:,} aUEC',f'Net balance change since first reading: {d["balance_net"]:+,} aUEC'])
            spoken+=f' You gained {d["gained"]:,} credits and lost or spent {d["lost"]:,} credits. '+(f'Net {"gain" if net>=0 else "loss"} of {abs(net):,} credits.')
            if d['gap_changes']:
                lines.append('Balance changed across a telemetry gap; that change is excluded from observed gains/losses.')
                if d['balance_net'] is not None and d['balance_net']!=net:
                    spoken+=f' Including unobserved balance changes, your net balance change is {"positive" if d["balance_net"]>=0 else "negative"} {abs(d["balance_net"]):,} credits.'
            if d['mixed_players']:lines.append('Pilot changed during the session; starting-to-current balance comparison unavailable.')
        lines.append('Only observed gameplay and balance changes count. Mission totals are tracked objective completions, not verified payouts. Identical unnamed ship hulls cannot be distinguished.')
        return '\n'.join(lines),spoken
