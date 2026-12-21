"""Pure wake-word routing, tested separately from microphone hardware."""
import re
def wake_command(text,words,now,deadline=0):
    text=' '.join(re.findall(r"[a-z0-9]+",text.casefold()))
    if not text:return None,deadline
    for word in words:
        word=' '.join(re.findall(r"[a-z0-9]+",word.casefold()))
        for prefix in ('hey '+word,word):
            if text==prefix:return None,now+10
            if text.startswith(prefix+' '):return text[len(prefix)+1:],0
    if now<deadline:return text,0
    return None,0

VOICE_MODES = ('Both', 'Push-to-talk', 'Wake word', 'Open Mic')
PTT_MODES = ('Both', 'Push-to-talk')
OPEN_MIC = 'Open Mic'
OPEN_MIC_SETTLE = .45


class OpenMicGate:
    """Wait for speaker echo to settle after playback or changing activation."""

    def __init__(self):
        self.ready_at = 0.0

    def hold(self, now):
        self.ready_at = now + OPEN_MIC_SETTLE

    def ready(self, now):
        return now >= self.ready_at


def open_mic_command(text):
    """Submit a finalized local transcript. Ignore blank/unknown-only results."""
    cleaned = ' '.join(re.sub(r'\[unk\]|<unk>', ' ', text, flags=re.I).split())
    return cleaned if re.search(r'\w', cleaned) else None
