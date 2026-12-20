"""Schedule live AI roast requests without storing canned jokes."""
import random
from dynamic_banter import Cue

def active_game(frame):
    """Accept confirmed gameplay; tolerate SDK frames missing game.state."""
    state=frame.get('game',{}).get('state')
    if state in (1,2,'GAME_STATE_FRONT_END','GAME_STATE_LOADING'):return False
    if state in (3,'GAME_STATE_IN_GAME'):return True
    actor=frame.get('actor',{}).get('state',{})
    return bool(frame and (actor.get('player_name') or actor.get('location') or frame.get('vehicle',{}).get('state')))

class RoastClock:
    """Independent elapsed-time schedule. Busy windows defer, not reset, a roast."""
    def __init__(self,rng=None):
        import threading
        self.rng=rng or random.Random()
        self.lock=threading.RLock()
        self.due=None; self.offline_since=None; self.pending=None
        self.line=None; self.serial=0; self.last_delivered=-1e9

    def poll(self,now,online,enabled,ready):
        with self.lock:
            if not enabled:
                self.due=self.pending=self.line=self.offline_since=None
                return None
            if not online:
                if self.offline_since is None:self.offline_since=now
                if now-self.offline_since>=30:
                    self.due=self.pending=self.line=None
                return None
            self.offline_since=None
            if self.due is None:self.due=now+self.rng.uniform(120,180)
            if self.pending is not None or now<self.due or not ready:return None
            if self.line is None:self.line=Cue('idle')
            self.serial+=1;self.pending=self.serial
            return self.pending,self.line

    def valid(self,ticket):
        with self.lock:return self.pending==ticket

    def finish(self,ticket,now,delivered,retry=True):
        with self.lock:
            if self.pending!=ticket:return
            self.pending=None
            if delivered:
                self.last_delivered=now
                self.due=now+self.rng.uniform(240,420)
                self.line=None
            elif not retry:
                self.due=now+self.rng.uniform(240,420);self.line=None
            else:
                # Keep the same request and try soon after the voice lane opens.
                self.due=now+5

