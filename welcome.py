"""One welcome per observed game session, based only on fresh telemetry."""
from flight_log import label
from ship_alerts import readings

class Welcome:
    def __init__(self):
        self.since=None; self.delivered=False
    def update(self,frame,now,ready=True,professional=False):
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
        parts=['Hello and welcome back.']
        parts.append('Current location: '+', '.join(names)+'.' if names else 'Current location not yet available.')
        name=label(ship.get('name')) or label(ship.get('class_name'))
        if name:parts.append('Reported vessel: '+name+'.')
        for key in ('Pilot','Hull','Shields'):
            value=values[key]
            if value is not None and (key=='Pilot' or name):parts.append(('Pilot health' if key=='Pilot' else key)+' at '+str(round(value*100))+' percent.')
        if not any(v is not None for v in values.values()):parts.append('Awaiting system status readings.')
        parts.append("Let's get started.")
        self.delivered=True
        return ' '.join(parts)
