"""Rare local comedy performances, independent of other commentary timers.

Short quotations from Idiocracy (2006), with original Heimdall setups and
punchlines. References: IMDb title tt0387808 (quotes) and the film's dialogue
transcript at https://www.stockq.org/moviescript/I/idiocracy.php.
No film audio, scenes, or actor voice replicas are included.
"""
import random

FIRST_DELAY = (45 * 60, 75 * 60)
REPEAT_DELAY = (60 * 60, 120 * 60)

# Each bit is a single short utterance for natural local TTS delivery.
BITS = (
    'Captain, a brief sample from the ancient film Idiocracy. Welcome to Costco, I love you. Apparently human diplomacy peaked in a wholesale warehouse.',
    'I have found an ancient explanation for all engineering failures, courtesy of Idiocracy. It\'s got electrolytes. Marvelous. We can dispense with the technical manuals.',
    'From the Idiocracy archives, a master class in liquid management. Water. Like out the toilet? I fear our species has come full circle.',
    'An old Earth economic theorist, as portrayed in Idiocracy, once concluded: I like money. Finally, a financial doctrine the entire fleet can understand.',
    'Captain, a historical entertainment review from Idiocracy. Ow, my balls! A rather succinct synopsis of what happens when humans combine gravity with poor judgment.',
    'The agricultural wisdom of ancient Earth, as preserved in Idiocracy. Brawndo\'s got what plants crave. Remind me never to hire that consultant for the hydroponics bay.',
)

class ComedyClock:
    """Elapsed in-game time, shuffled bits, quiet-window deferral.

    Offline time pauses the countdown; disable resets the first timer.
    Reserve a full repeat interval when queued so a dropped or interrupted
    performance does not retry or bombard the pilot.
    """
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.due = None
        self.offline_since = None
        self.bag = []
        self.last = None

    def poll(self, now, online, enabled, ready):
        if not enabled:
            self.due = self.offline_since = None
            return None
        if not online:
            if self.due is not None and self.offline_since is None:
                self.offline_since = now
            return None
        if self.offline_since is not None:
            self.due += max(0, now - self.offline_since)
            self.offline_since = None
        if self.due is None:
            self.due = now + self.rng.uniform(*FIRST_DELAY)
        if not ready or now < self.due:
            return None
        if not self.bag:
            self.bag = list(BITS)
            self.rng.shuffle(self.bag)
            if self.bag[-1] == self.last:
                self.bag[0], self.bag[-1] = self.bag[-1], self.bag[0]
        self.last = self.bag.pop()
        self.due = now + self.rng.uniform(*REPEAT_DELAY)
        return self.last
