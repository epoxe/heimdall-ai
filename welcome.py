"""One welcome per observed game session, based only on fresh telemetry."""
from flight_log import label
from ship_alerts import readings

def _low(values, key, limit=.5):
    value=values.get(key)
    return value is not None and value<=limit

class Welcome:
    def __init__(self):
        self.since=None; self.delivered=False
    def update(self,frame,now,ready=True,professional=False,mode=None,roast=False):
        state=frame.get('game',{}).get('state')
        if state=='GAME_STATE_FRONT_END':
            self.since=None; self.delivered=False
        if state!='GAME_STATE_IN_GAME':
            self.since=None; return None
        if self.delivered:return None
        if self.since is None:self.since=now
        actor=frame.get('actor',{}).get('state',{})
        loc=actor.get('location',{}) or {}
        names=[label(x) for x in loc.get('hierarchy',[])]; names=[x for x in names if x]
        if not ready or now-self.since<3 or (not names and now-self.since<12):return None
        ship,values=readings(frame)
        viking=not professional and (mode in (None,'Viking'))
        if professional:
            parts=['Welcome back.']
        elif viking:
            parts=['You are back. Try not to embarrass the ship.']
        elif mode=='Maximum sarcasm':
            parts=['Hello and welcome back.']
        else:
            parts=['Hello and welcome back.']
        parts.append('Current location: '+', '.join(names)+'.' if names else 'Current location not yet available.')
        name=label(ship.get('name')) or label(ship.get('class_name'))
        if name:parts.append(('You are in '+name+'.') if viking else ('Reported vessel: '+name+'.'))
        for key in ('Pilot','Hull','Shields'):
            value=values[key]
            if value is not None and (key=='Pilot' or name):parts.append(('Pilot health' if key=='Pilot' else key)+' at '+str(round(value*100))+' percent.')
        if not any(v is not None for v in values.values()):parts.append('Awaiting system status readings.')
        low=[key for key in ('Pilot','Hull','Shields') if _low(values,key) and (key=='Pilot' or name)]
        if viking and low:
            parts.append('Deal with '+(' and '.join('pilot health' if k=='Pilot' else k.lower() for k in low))+' before you get clever.')
        elif viking:
            parts.append('Let us see if today is the day you fly like you have done this before.')
        elif professional:
            parts.append('Ready when you are.')
        else:
            parts.append("Let's get started.")
        if roast and viking and low:
            parts.append('I am not carrying this ship for you.')
        self.delivered=True
        return ' '.join(parts)
