"""A silent lead and tail give audio endpoints time to start and drain."""
import math
from xml.sax.saxutils import escape

DEFAULT_LEAD_MS=350
TAIL_MS=120
LEAD_OPTIONS=(150,350,600,900)

def lead_ms(value=DEFAULT_LEAD_MS):
    try:
        value=float(value)
        if not math.isfinite(value):return DEFAULT_LEAD_MS
        return max(150,min(1000,round(value)))
    except (ValueError,TypeError,OverflowError):return DEFAULT_LEAD_MS

def silence_blocks(rate,ms,block_ms=20):
    """Exact number of zero-valued mono int16 samples, in cancellable blocks."""
    remaining=max(0,round(rate*ms/1000))
    step=max(1,round(rate*block_ms/1000))
    while remaining:
        n=min(step,remaining)
        yield bytes(n*2)
        remaining-=n

def sapi_padded(text,lead=DEFAULT_LEAD_MS):
    """SAPI XML fragment; text is escaped so user text cannot become control markup."""
    # Discard invalid XML control characters without changing ordinary speech.
    import re
    safe=escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',' ',str(text)))
    return f'<silence msec="{lead_ms(lead)}"/>{safe}<silence msec="{TAIL_MS}"/>'
