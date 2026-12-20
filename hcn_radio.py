"""HCN's public live streams. No caching or redistribution of broadcast audio."""
import os
import re
import threading
import time
from pathlib import Path
from radio_tracks import parse_track
from hcn_metadata import fetch_track

# Observed in the official HCN web player's audio element, 2026-12-19.
STATIONS=(
    ('Radio One','305.5','https://hcnradio.ddns.me/stream/1/'),
    ('Radio Two','315.0','https://hcnradio.ddns.me/stream/2/'),
    ('Investigative','319.7','https://hcnradio.ddns.me/stream/3/'),
    ('Beats','320.0','https://hcnradio.ddns.me/stream/4/'),
    ('Classical','317.9','https://hcnradio.ddns.me/stream/5/'),
)
def parse_radio(text):
    """Match explicit radio commands before any game or AI routing."""
    phrase=' '.join(re.findall(r'[a-z0-9]+',text.lower()))
    phrase=re.sub(r'^(?:hey )?(?:heimdall |heim doll |heim dal |heim dale |heimdahl |computer )?(?:(?:can|could|would) you )?(?:please )?', '', phrase)
    phrase=re.sub(r' (?:please|for me|right now|now)$', '', phrase)
    phrase=phrase.replace(' the ', ' ')
    if phrase in ('play radio','start radio','turn on radio','radio on','resume radio','play hcn','play hcn radio'):return 'play'
    if phrase in ('stop radio','turn off radio','radio off','pause radio','stop hcn radio'):return 'stop'
    if phrase in ('next radio station','next station','change radio station','skip radio station','skip station','next radio',
                  'next channel','next radio channel','change channel','change radio channel','switch channel','switch radio channel',
                  'skip channel','skip radio channel','change station','switch station','switch radio station',
                  'go to next station','go to next channel','go to next radio station','go to next radio channel'):return 'next'
    if phrase in ('previous radio station','previous station','last radio station','previous radio',
                  'previous channel','previous radio channel','last channel','last radio channel','radio channel back',
                  'go to previous station','go to previous channel','go back a channel','go back one channel'):return 'previous'
    return None

def volume(value):
    try:return max(0,min(100,round(float(value))))
    except (ValueError,TypeError,OverflowError):return 35

def effective_volume(base,ducked):
    level=volume(base)
    # Keep 80% of the current radio slider level, rounded to the nearest integer.
    return (4*level+2)//5 if ducked else level

class VLCBackend:
    """All libVLC calls are made on the radio thread. VLC is optional."""
    def __init__(self):
        self.dll_dir=None
        if os.name=='nt':
            directories=[Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'VideoLAN'/'VLC',Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'VideoLAN'/'VLC']
            for directory in directories:
                if (directory/'libvlc.dll').is_file():
                    self.dll_dir=os.add_dll_directory(str(directory))
                    os.environ.setdefault('PYTHON_VLC_LIB_PATH',str(directory/'libvlc.dll'))
                    os.environ.setdefault('PYTHON_VLC_MODULE_PATH',str(directory/'plugins'))
                    os.environ.setdefault('VLC_PLUGIN_PATH',str(directory/'plugins'))
                    break
        try:
            import vlc
            self.vlc=vlc
            self.instance=vlc.Instance('--no-video','--no-video-title-show','--network-caching=1000','--quiet')
            if self.instance is None:raise RuntimeError('libVLC could not initialize')
            self.player=self.instance.media_player_new()
            self.media=None
        except Exception as exc:
            if self.dll_dir:self.dll_dir.close()
            raise RuntimeError('Install 64-bit VLC Media Player from videolan.org and run Install.bat again.') from exc
    def tune(self,url,level):
        self.stop()
        self.media=self.instance.media_new(url)
        self.player.set_media(self.media)
        self.player.audio_set_volume(0)
        if self.player.play()==-1:raise RuntimeError('Stream could not open')
        self.player.audio_set_volume(level)
    def level(self,value):
        return self.player.audio_set_volume(value)==0
    def state(self):
        state=self.player.get_state()
        if state==self.vlc.State.Playing:return 'playing'
        if state in (self.vlc.State.Error,self.vlc.State.Ended):return 'error'
        if state==self.vlc.State.Stopped:return 'stopped'
        return 'tuning'
    def track(self,station):
        if self.media is None:return None
        def meta(name):
            try:return self.media.get_meta(getattr(self.vlc.Meta,name)) or ''
            except Exception:return ''
        return parse_track(meta('NowPlaying'),meta('Artist'),meta('Title'),station)
    def stop(self):
        self.player.stop()
        if self.media is not None:self.media.release();self.media=None
    def close(self):
        self.stop();self.player.release();self.instance.release()
        if self.dll_dir:self.dll_dir.close()

class Radio:
    def __init__(self,base=35,duck=lambda:False,notify=lambda message:None,backend=VLCBackend,metadata_fetch=None,metadata_interval=15.):
        self._lock=threading.Lock();self._wake=threading.Event();self._closed=threading.Event()
        self._base=volume(base);self._station=0;self._playing=False;self._generation=0
        self._duck=duck;self._notify=notify;self._backend=backend
        self._status='OFF';self._thread=None;self._track=None;self._track_serial=0
        self._meta_fetch=metadata_fetch if metadata_fetch is not None else (fetch_track if backend is VLCBackend else None)
        self._meta_interval=max(.1,float(metadata_interval))
        self._meta_wake=threading.Event();self._meta_thread=None
        self._on_air=False;self._web_until=0.;self._web_generation=-1

    @property
    def status(self):
        with self._lock:return self._status
    @property
    def track(self):
        with self._lock:return (self._track_serial,self._track) if self._track is not None else (None,None)
    def _set_track(self,track,gen):
        with self._lock:
            if gen!=self._generation or not self._playing:return
            if track==self._track:return
            self._track=track;self._track_serial+=1
    def _publish_vlc(self,track,gen):
        # Website data wins for its short validity window; VLC remains a fallback.
        with self._lock:
            if gen!=self._generation or not self._playing or not self._on_air:return
            if self._web_generation==gen and time.monotonic()<self._web_until:return
            if track!=self._track:self._track=track;self._track_serial+=1
    def _mark_playback(self,gen,on_air):
        with self._lock:
            if gen!=self._generation:return
            changed=self._on_air!=on_air
            self._on_air=on_air
            if not on_air:
                self._web_until=0.;self._web_generation=-1
                if self._track is not None:self._track=None;self._track_serial+=1
        if changed:self._meta_wake.set()
    def _metadata_loop(self):
        previous=-1;due=0.
        while not self._closed.is_set():
            self._meta_wake.clear()
            with self._lock:
                gen,index,on_air=self._generation,self._station,self._on_air and self._playing
            now=time.monotonic()
            if gen!=previous:
                previous=gen;due=0.
            if not on_air:
                due=0.
            elif now>=due:
                try:
                    track=self._meta_fetch(STATIONS[index][0])
                    with self._lock:
                        # HTTP may complete after a station change or stop.
                        if gen==self._generation and self._playing and self._on_air:
                            self._web_generation=gen
                            self._web_until=time.monotonic()+max(25.,self._meta_interval*2)
                            if track!=self._track:self._track=track;self._track_serial+=1
                    due=time.monotonic()+self._meta_interval
                except Exception:
                    # Never block/restart VLC when metadata is temporarily unavailable.
                    due=time.monotonic()+min(5.,self._meta_interval)
            if not on_air:wait=.25
            else:wait=max(.05,min(.25,due-time.monotonic()))
            self._meta_wake.wait(wait)
    def _set_status(self,value,gen=None):
        with self._lock:
            if gen is not None and gen!=self._generation:return
            if self._status==value:return
            self._status=value
        self._notify(value)
    def set_volume(self,value):
        with self._lock:self._base=volume(value)
        self._wake.set()
    def command(self,action):
        with self._lock:
            if action=='stop':self._playing=False
            elif action in ('play','next','previous'):
                if action=='next':self._station=(self._station+1)%len(STATIONS)
                if action=='previous':self._station=(self._station-1)%len(STATIONS)
                # Play when already tuned is idempotent.
                if action=='play' and self._playing:return
                self._playing=True
            else:return
            self._generation+=1
            self._track=None;self._track_serial+=1;self._on_air=False;self._web_until=0.;self._web_generation=-1
            self._status='TUNING '+STATIONS[self._station][0] if self._playing else 'OFF'
            if self._thread is None:
                self._thread=threading.Thread(target=self._run,name='HCN radio',daemon=True)
                self._thread.start()
            if self._meta_fetch is not None and self._meta_thread is None:
                self._meta_thread=threading.Thread(target=self._metadata_loop,name='HCN metadata',daemon=True)
                self._meta_thread.start()
        self._wake.set();self._meta_wake.set()
    def close(self):
        with self._lock:self._track=None;self._playing=False;self._on_air=False
        self._closed.set();self._wake.set();self._meta_wake.set()
    def _run(self):
        player=None;seen=-1;last_level=None;last_duck=-1e9;started=0;playing=False;next_metadata=0.
        try:
            while not self._closed.is_set():
                with self._lock:gen,index,wanted,base=self._generation,self._station,self._playing,self._base
                now=time.monotonic()
                if self._duck():last_duck=now
                # Fast quieting; short release hold avoids volume pumping between words.
                target=effective_volume(base,now-last_duck<.35)
                if gen!=seen:
                    seen=gen;last_level=None;playing=False;next_metadata=0.
                    try:
                        if player:player.stop()
                        if wanted:
                            if player is None:player=self._backend()
                            player.tune(STATIONS[index][2],target);started=now
                    except Exception as exc:
                        self._fail(gen,'RADIO ERROR: '+str(exc))
                        wanted=False
                        if player:
                            try:player.stop()
                            except Exception:pass
                if wanted and player:
                    try:
                        state=player.state()
                        if state=='playing':
                            self._mark_playback(gen,True)
                            if not playing:
                                self._set_status('ON AIR | '+STATIONS[index][0]+' '+STATIONS[index][1],gen)
                                playing=True;last_level=None
                            if now>=next_metadata:
                                next_metadata=now+2
                                # Metadata reads do not parse or open a second stream.
                                try:track=player.track(STATIONS[index][0])
                                except Exception:track=None
                                self._publish_vlc(track,gen)
                        elif state=='error' or state=='stopped' and now-started>2 or now-started>20 and not playing:
                            raise RuntimeError('Stream unavailable. Try next radio station or play radio again.')
                        if state!='playing':self._mark_playback(gen,False)
                        if last_level!=target and player.level(target):last_level=target
                    except Exception as exc:
                        self._fail(gen,'RADIO ERROR: '+str(exc))
                        try:player.stop()
                        except Exception:pass
                self._wake.wait(.05 if wanted else .25);self._wake.clear()
        finally:
            if player:
                try:player.close()
                except Exception:pass
    def _fail(self,gen,message):
        with self._lock:
            if gen!=self._generation:return
            self._playing=False;self._track=None;self._track_serial+=1;self._on_air=False;self._web_until=0.
        self._set_status(message,gen)
