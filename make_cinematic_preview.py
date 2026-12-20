"""Preview the actual clip player from Rhubarb cue JSON and a WAV recording.
Usage: python make_cinematic_preview.py audio.wav cues.json output.mp4
FFmpeg is only needed for this preview/export, not the Windows application.
"""
import json,subprocess,sys,wave
from cinematic_avatar import frame,track_pose
from lip_sync import validate_cues
def make(wav,cue_file,out):
    with wave.open(wav,'rb') as f:d=f.getnframes()/f.getframerate()
    cues=validate_cues(json.load(open(cue_file)),d)
    fps=30; lead=1.4; total=d+lead+3.5; size=416
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size}x{size}','-r',str(fps),'-i','pipe:0','-i',wav,'-af',f'adelay={int(lead*1000)}:all=1,apad','-t',str(total),'-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',out]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(round(total*fps)):
        t=i/fps;name=track_pose((cues,lead),t)
        proc.stdin.write(frame(name,size,t).tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('Preview encoding failed')
if __name__=='__main__':make(*sys.argv[1:])
