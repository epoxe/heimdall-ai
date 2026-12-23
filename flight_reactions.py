"""Five read-only cockpit reactions using fields in the bundled SDK schema."""
import time
from roasts import active_game

RETRACTED='VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED'
DEPLOYED='VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED'
MOVING=('VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYING','VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTING',2,4)
MODES={1:'NAV',2:'SCM',3:'Stealth','VEHICLE_MASTER_MODE_NAVIGATION':'NAV',
       'VEHICLE_MASTER_MODE_SCM':'SCM','VEHICLE_MASTER_MODE_STEALTH':'Stealth'}
COOLDOWN=35.
GLOBAL_GAP=12.
EXPIRY=18.

def boolean(value):
    return value if type(value) is bool else None

def availability(settings,field):
    item=settings.get(field)
    # Omitted/unsupported settings are not evidence of an inactive system.
    return boolean(item.get('active')) if isinstance(item,dict) and item.get('enabled') is True else None

def observed(frame):
    v=frame.get('vehicle',{}).get('state',{})
    a=frame.get('actor',{}).get('state',{})
    f=v.get('flight',{});st=f.get('state',{});settings=f.get('settings',{})
    ident=(v.get('class_name'),v.get('name'),a.get('seat_name'))
    if not active_game(frame) or not any(ident[:2]) or a.get('crew_role') not in (1,'ACTOR_CREW_ROLE_PILOT') or v.get('type') not in (1,'VEHICLE_TYPE_SPACESHIP') or v.get('power',{}).get('powerplants') is not True or v.get('quantum_travel',{}).get('state') in (4,'QUANTUM_TRAVEL_STATE_TRAVELING'):
        return None,{}
    raw=st.get('gear')
    gear='down' if raw in (3,DEPLOYED) else 'up' if raw in (1,RETRACTED) else 'moving' if raw in MOVING else None
    return ident,{'gear':gear,'landed':boolean(st.get('is_landed')),
                  'coupled':availability(settings,'ifcs_coupled'),
                  'g_safe':availability(settings,'ifcs_g_safe'),
                  'master':MODES.get(v.get('master_mode',{}).get('mode'))}

def response(key,value,professional,mode=None):
    lines={
        'gear': ('Landing gear fully deployed.','Landing gear retracted.'),
        'landed': ('Touchdown confirmed.','Liftoff confirmed.'),
        'coupled': ('Coupled flight mode active.','Decoupled flight mode active. Manage your momentum.'),
        'g_safe': ('G-safe enabled.','G-safe disabled. Watch your acceleration.')}
    if key=='gear':return lines[key][0 if value=='down' else 1]
    if key=='master':
        return {'NAV':'Navigation master mode selected.','SCM':'Combat maneuvering master mode selected.','Stealth':'Stealth master mode selected.'}[value]
    if key=='landed' and value and not professional:
        if mode=='Viking':
            return 'Touchdown confirmed. We are on the ground. Check hull and gear before you leave the seat.'
        return 'Touchdown confirmed.'
    if key=='coupled' and not value and not professional:
        if mode=='Viking':
            return 'Decoupled. The ship will keep the momentum you gave it.'
        return 'Decoupled flight mode active. Momentum is your problem now.'
    return lines[key][0 if value else 1]

class FlightReactions:
    def __init__(self):
        self.identity=None;self.stable={};self.candidate={};self.pending={}
        self.last={};self.next_at=0.
    def reset(self):
        self.identity=None;self.stable.clear();self.candidate.clear();self.pending.clear()
    def update(self,frame,connection,*,ready=True,enabled=True,danger=False,professional=False,now=None,mode=None):
        now=time.monotonic() if now is None else now
        ident,values=observed(frame)
        if not enabled or ident is None:
            self.reset();return None
        identity=(connection,ident)
        if self.identity!=identity:
            self.reset();self.identity=identity
        for key,value in values.items():
            if value is None:
                self.stable.pop(key,None);self.candidate.pop(key,None);self.pending.pop(key,None);continue
            if value=='moving':
                self.candidate.pop(key,None);self.pending.pop(key,None);continue
            if key not in self.stable:
                self.stable[key]=value;continue
            if value==self.stable[key]:
                self.candidate.pop(key,None);continue
            trial=self.candidate.get(key)
            if not trial or trial[0]!=value:
                self.candidate[key]=(value,now);continue
            if now-trial[1]<.65:continue
            self.stable[key]=value;self.candidate.pop(key,None)
            self.pending.pop(key,None)
            if now-self.last.get(key,-1e9)>=COOLDOWN:
                self.pending[key]=(value,now+EXPIRY)
        if danger:
            self.pending.clear();return None
        for key,(value,until) in list(self.pending.items()):
            if now>until or self.stable.get(key)!=value or key in self.candidate:
                self.pending.pop(key,None)
        if not ready or now<self.next_at:return None
        # Flight config is useful, but landing and G-safe take precedence.
        for key in ('landed','g_safe','gear','coupled','master'):
            if key in self.pending:
                value,_=self.pending.pop(key);self.last[key]=now;self.next_at=now+GLOBAL_GAP
                return response(key,value,professional,mode)
