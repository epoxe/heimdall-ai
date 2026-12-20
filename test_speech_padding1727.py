import math,struct,threading,unittest
import numpy  # load before mocking sys.modules to avoid reimport side effects
from unittest.mock import Mock,MagicMock,patch
from types import SimpleNamespace
from xml.etree import ElementTree
from pathlib import Path
from neural_voice import NeuralVoice
from voice_engines import RemoteVoice
from voice_fx import VoiceFX
from speech_padding import lead_ms,silence_blocks,sapi_padded,TAIL_MS
from upgrades import windows_speech
from core import load_config
import tempfile,json,queue

class PlaybackPaddingTests(unittest.TestCase):
    def setUp(self):
        self.rate=8000
        self.pcm=struct.pack('<4800h',*([12345,-12345]*2400))
        self.v=NeuralVoice.__new__(NeuralVoice)
        self.v.config={'voice_depth':'Normal','voice_glitches':False,'robot_voice':'Original'}
        self.v.fx=VoiceFX()
        self.v.synthesize=Mock(return_value=(self.pcm,self.rate))
        self.sd=MagicMock()
        self.stream=self.sd.RawOutputStream.return_value.__enter__.return_value
    def recorded(self,stream=None):
        return b''.join(c.args[0] for c in (stream or self.stream).write.call_args_list)
    def test_exact_first_and_last_samples_survive(self):
        on_pcm=Mock();fault=Mock()
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            self.v.speak('First word',on_pcm=on_pcm,on_glitch=fault)
        self.sd.RawOutputStream.assert_called_once_with(samplerate=self.rate,channels=1,dtype='int16',latency='high')
        before=bytes(round(self.rate*.350)*2);after=bytes(round(self.rate*TAIL_MS/1000)*2)
        self.assertEqual(self.recorded(),before+self.pcm+after)
        self.assertEqual(b''.join(c.args[0] for c in on_pcm.call_args_list),self.pcm)
        self.assertEqual(on_pcm.call_args_list[-1].args,(b'',))
        self.assertFalse(any(c.args[0] for c in fault.call_args_list))
    def test_custom_lead_and_volume(self):
        self.v.config['speech_lead_ms']=600
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            self.v.speak('Test',get_volume=lambda:0)
        self.assertEqual(self.recorded(),bytes(len(self.pcm)+round(self.rate*(.600+TAIL_MS/1000))*2))
    def test_abort_during_padding_has_no_speech(self):
        stop=threading.Event();on_pcm=Mock()
        self.stream.write.side_effect=lambda _:stop.set()
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            self.v.speak('Test',stop=stop,on_pcm=on_pcm)
        self.stream.abort.assert_called_once()
        self.stream.write.assert_called_once()
        self.assertFalse(any(self.recorded()))
        on_pcm.assert_called_once_with(b'')
    def test_pre_cancel_does_not_open_device(self):
        stop=threading.Event();stop.set()
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            self.v.speak('Test',stop=stop)
        self.sd.RawOutputStream.assert_not_called();self.v.synthesize.assert_not_called()
    def test_remote_multi_sentence_is_one_natural_utterance(self):
        service=Mock();service.synthesize.return_value=(self.pcm,self.rate)
        v=RemoteVoice(service,'kokoro',dict(self.v.config))
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            v.speak('One sentence. Another sentence.')
        self.assertEqual(service.synthesize.call_count,1)
        self.assertEqual(service.synthesize.call_args.args[2],'One sentence. Another sentence.')
        self.assertEqual(self.sd.RawOutputStream.call_count,1)
        one=bytes(round(self.rate*.350)*2)+self.pcm+bytes(round(self.rate*.120)*2)
        self.assertEqual(self.recorded(),one)
    def test_long_reply_prefetch_and_single_stream(self):
        first='First sentence '+('word '*40).strip()+'.'
        second='Second section '+('word '*40).strip()+'.'
        third='Last section '+('word '*40).strip()+'.'
        started=threading.Event();write_started=threading.Event()
        def synth(key,cfg,text,length,**kwargs):
            if text==second:
                started.set()
                self.assertTrue(write_started.wait(2))
            return self.pcm,self.rate
        service=Mock();service.synthesize.side_effect=synth
        v=RemoteVoice(service,'kokoro',dict(self.v.config))
        def write(_):
            self.assertTrue(started.wait(2))
            write_started.set()
        self.stream.write.side_effect=write
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            v.speak(' '.join((first,second,third)))
        self.assertEqual([c.args[2] for c in service.synthesize.call_args_list],[first,second,third])
        self.sd.RawOutputStream.assert_called_once()
        self.assertEqual(self.recorded(),bytes(round(self.rate*.35)*2)+self.pcm*3+bytes(round(self.rate*.12)*2))
    def test_cancel_long_response_stops_prefetch_and_aborts_stream(self):
        stop=threading.Event();started=threading.Event()
        first='First '+('word '*42).strip()+'.'
        second='Second '+('word '*42).strip()+'.'
        def synth(key,cfg,text,length,**kwargs):
            if text==second:
                started.set()
                self.assertTrue(kwargs['stop'].wait(2))
                return b'',self.rate
            return self.pcm,self.rate
        service=Mock();service.synthesize.side_effect=synth
        v=RemoteVoice(service,'kokoro',dict(self.v.config))
        def write(_):
            self.assertTrue(started.wait(2))
            stop.set()
        self.stream.write.side_effect=write
        on_pcm=Mock()
        with patch.dict('sys.modules',{'sounddevice':self.sd}):
            v.speak(first+' '+second,stop=stop,on_pcm=on_pcm)
        self.stream.abort.assert_called_once()
        on_pcm.assert_called_once_with(b'')
        self.assertIsNone(v.stop)
    def test_remote_two_sentences_one_lip_sync_pass(self):
        service=Mock();service.synthesize.return_value=(self.pcm,self.rate)
        v=RemoteVoice(service,'kokoro',dict(self.v.config))
        callback=Mock();cues=((0,.6,'A'),)
        with patch.dict('sys.modules',{'sounddevice':self.sd}),patch('lip_sync.analyze',return_value=cues) as analyze:
            v.speak('First. Second.',on_visemes=callback)
        analyze.assert_called_once()
        self.assertEqual(analyze.call_args.args[2],'First. Second.')
        self.assertEqual(callback.call_count,2)
        self.assertEqual(callback.call_args.args,((),0.))
    def test_protected_onset_does_not_fault(self):
        fx=VoiceFX();fx.wait=0
        samples=struct.pack('<16000h',*([12345,-12345]*8000))
        chunks=list(fx.blocks(samples,8000,'Normal',True,protect_start=.45))
        self.assertTrue(all(not fault for _,fault in chunks[:23]))
        self.assertTrue(any(fault for _,fault in chunks[23:]))
    def test_silence_counts_and_bounds(self):
        self.assertEqual(lead_ms(None),350)
        self.assertEqual(lead_ms(float('nan')),350)
        self.assertEqual(lead_ms(-1),150)
        self.assertEqual(lead_ms(5000),1000)
        for rate in (8000,22050,24000,44100,48000):
            data=b''.join(silence_blocks(rate,350))
            self.assertEqual(len(data),2*round(rate*350/1000))
            self.assertFalse(any(data))
    def test_existing_config_gets_default(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text(json.dumps({'voice_volume':.37}))
            cfg=load_config(p)
            self.assertEqual(cfg['speech_lead_ms'],350)
            self.assertEqual(cfg['voice_volume'],.37)

class WindowsPaddingTests(unittest.TestCase):
    def test_xml_safe(self):
        frag=sapi_padded('A & B <silence msec="900"/>',600)
        root=ElementTree.fromstring('<root>'+frag+'</root>')
        self.assertEqual(len(root),2)
        self.assertEqual(root[0].attrib,{'msec':'600'})
        self.assertEqual(root[0].tail,'A & B <silence msec="900"/>')
        self.assertEqual(root[1].attrib,{'msec':'120'})
    def test_regular_windows_path_passes_padding(self):
        engine=Mock();engine.isBusy.return_value=False;stop=threading.Event()
        with patch('upgrades.sys.platform','win32'):
            windows_speech(engine,'Nix one',.7,stop,600)
        engine.say.assert_called_once_with(sapi_padded('Nix one',600))
    def test_warning_sapi_path_uses_explicit_xml(self):
        from ship_alerts import speak_alerts,enqueue
        a=SimpleNamespace(cfg={'voice_engine':'windows','speech_lead_ms':900},volume=1,alert_audio=Mock(),
            alert_active=threading.Event(),alert_stop=threading.Event(),interrupt=threading.Event(),
            stop=threading.Event(),alarms=queue.PriorityQueue(),events=queue.Queue(),alert_rank=2,alert_fallback=False)
        windows=Mock();windows.GetVoices.return_value.Count=0
        windows.WaitUntilDone.return_value=True
        windows.Speak.side_effect=lambda *args:a.stop.set()
        client=Mock();client.Dispatch.return_value=windows
        win32com=SimpleNamespace(client=client)
        enqueue(a,'Warning at NYX I.')
        with patch.dict('sys.modules',{'pythoncom':Mock(),'win32com':win32com,'win32com.client':client}):
            speak_alerts(a,None)
        windows.Speak.assert_called_once_with(sapi_padded('Warning at Nix one.',900),9)
