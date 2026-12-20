"""Render a demonstration of the live avatar compositor with synthetic PCM activity.
Run with Python and Pillow; no Windows audio or game client necessary.
"""
import math
from PIL import Image
from avatar import PixelAvatar
class Canvas:
    def create_image(self,*a,**k):return 1
    def itemconfigure(self,*a,**k):pass
def make(path='HEIMDALL_Animation_Preview.webp'):
    frames=[]
    last=[None]
    def photo(image,**kw):
        last[0]=image
        return image
    a=PixelAvatar(Canvas(),photo_factory=photo)
    a.set_size(320)
    # 4 seconds of quiet ring motion, 5 seconds of speech, then quiet.
    # Suppress other optional gestures so the fixed-camera effect is obvious.
    for i in range(300):
        t=i/25
        speaking=4<=t<9
        e=t-4
        level=max(0,min(1,.44+.32*math.sin(e*math.tau*2.3)+.19*math.sin(e*math.tau*4.7+.9))) if speaking else 0
        if speaking and int(e*8)%11 in (8,9):level=0.
        a.render(speaking=speaking,level=level,now=t,listening=not speaking)
        if i==0 or last[0] is not None:
            frames.append(a.photo.copy())
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=40,loop=0,quality=83,method=3)
if __name__=='__main__':make()
