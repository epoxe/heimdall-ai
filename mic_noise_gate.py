"""Local mono PCM noise gate for the speech recognizer."""
from array import array
from collections import deque
import math
import sys

OFF = -71
MIN_THRESHOLD = -70
MAX_THRESHOLD = -20
METER_FLOOR = -72


def threshold_value(value):
    try:
        return max(OFF, min(MAX_THRESHOLD, round(float(value))))
    except (ValueError, TypeError, OverflowError):
        return OFF


def level_db(raw):
    samples = array('h')
    samples.frombytes(raw)
    if sys.byteorder != 'little':
        samples.byteswap()
    energy = sum(sample * sample for sample in samples)
    if not energy:
        return float(METER_FLOOR)
    return max(METER_FLOOR, 10 * math.log10(energy / (len(samples) * 32768**2)))


class NoiseGate:
    """Lower quiet background to PCM silence while preserving speech onset."""
    def __init__(self, rate):
        self.hold_samples = round(rate * .25)
        self.lookback_samples = round(rate * .15)
        self.threshold = OFF
        self.reset()

    def reset(self):
        self.open = False
        self.remaining = 0
        self.buffer = deque()
        self.buffer_samples = 0

    def process(self, raw, threshold):
        if threshold != self.threshold:
            self.reset()
            self.threshold = threshold
        if threshold == OFF:
            return raw
        level = level_db(raw)
        size = len(raw) // 2
        if level >= threshold - (4 if self.open else 0):
            self.remaining = self.hold_samples
            if self.open:
                return raw
            self.open = True
            # Keep up to 150 ms of softer audio preceding the trigger.
            lead = b''.join(self.buffer)
            self.buffer.clear()
            self.buffer_samples = 0
            return lead + raw
        if self.open and self.remaining > 0:
            self.remaining = max(0, self.remaining - size)
            return raw
        self.open = False
        self.buffer.append(raw)
        self.buffer_samples += size
        while self.buffer_samples > self.lookback_samples and self.buffer:
            self.buffer_samples -= len(self.buffer.popleft()) // 2
        # Let the recognizer's silence/phrase timer advance while gated.
        return bytes(len(raw))
