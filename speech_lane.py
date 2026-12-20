"""Serialize all Heimdall audio. Only immediate critical alerts may preempt speech."""
import threading

class SpeechLane:
    def __init__(self):
        self.lock=threading.Lock()
        self.owner=None
        self.rank=None

    def try_normal(self,app,effect=False):
        with self.lock:
            alarms=getattr(app,'alarms',None)
            if (self.owner is not None or app.stop.is_set() or
                (alarms is not None and not alarms.empty())):return False
            if not effect:app.interrupt.clear()
            self.owner='effect' if effect else 'normal'
            return True

    def wait_normal(self,app):
        while not app.stop.is_set():
            if self.try_normal(app):return True
            app.stop.wait(.025)
        return False

    def _critical_locked(self,app):
        if self.owner=='normal':
            app.interrupt.set()
        elif self.owner=='alert' and self.rank is not None and self.rank>0:
            app.alert_stop.set()
        # Effect playback checks pending warnings and stops itself.

    def critical(self,app):
        with self.lock:self._critical_locked(app)

    def try_alert(self,app,rank):
        with self.lock:
            if app.stop.is_set():return False
            if self.owner is not None:
                if rank==0:self._critical_locked(app)
                return False
            busy=getattr(app,'busy',None)
            # A held key during ongoing processing is waiting, not recording.
            # Do not deadlock an ordinary reply behind an alert and a held PTT.
            recording_ptt=getattr(app,'ptt_active',False) and not (busy is not None and busy.is_set())
            if rank!=0 and (recording_ptt or getattr(app,'wake_pending',False)):
                return False
            self.owner='alert';self.rank=rank
            app.alert_stop.clear()
            app.alert_rank=rank
            app.alert_active.set()
            return True

    def release(self,app,owner):
        with self.lock:
            if self.owner!=owner:return
            if owner=='alert':app.alert_active.clear()
            self.owner=None;self.rank=None

_create_lock=threading.Lock()
def lane_for(app):
    """Actual app creates the lane at startup; lazy initialization aids standalone tests."""
    with _create_lock:
        if not hasattr(app,'speech_lane'):app.speech_lane=SpeechLane()
        return app.speech_lane
