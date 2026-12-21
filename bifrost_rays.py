"""Transient prismatic light emitted by the rotating Bifröst background."""
from functools import lru_cache
import math

from PIL import Image, ImageDraw, ImageFilter

CANVAS = 208
VOLLEY_INTERVAL = 6
FIRST_VOLLEY = 3.5
DURATION = 2.4
FPS = 30
# Each volley fans in a new direction. Angles are clockwise in image space.
VOLLEYS = (
    (197, 221, 334, 352),
    (13, 31, 152, 179),
    (3, 183, 208, 320),
    (19, 161, 227, 306),
)
SPECTRUM = ((102, 77, 255), (63, 164, 255), (87, 242, 237), (122, 255, 151),
            (255, 237, 114), (255, 145, 74), (255, 86, 144))


def phase(now):
    volley, age = divmod(now - FIRST_VOLLEY, VOLLEY_INTERVAL)
    if age >= DURATION:
        return None
    return int(volley) % len(VOLLEYS), int(age * FPS)


def ribbon(angle, length, start_width, end_width, offset=0):
    radians = math.radians(angle)
    x, y = math.cos(radians), math.sin(radians)
    center_x, center_y = 104, 85
    start, end = 70, 70 + length

    def point(distance, side):
        return center_x + x * distance - y * side, center_y + y * distance + x * side

    return [point(start, start_width + offset / 4), point(end, end_width + offset),
            point(end, -end_width + offset), point(start, -start_width + offset / 4)]


@lru_cache(maxsize=80)
def overlay(index, tick):
    """Render only during a burst. The portrait is composited later."""
    fog = Image.new('RGBA', (CANVAS, CANVAS))
    bands = Image.new('RGBA', fog.size)
    glow = ImageDraw.Draw(fog)
    rays = ImageDraw.Draw(bands)
    for beam, angle in enumerate(VOLLEYS[index]):
        age = max(0, (tick / FPS - beam * .11) / (DURATION - .33))
        if not 0 < age < 1:
            continue
        # Fast travel outward, then a smooth tail as the burst fades.
        power = math.sin(math.pi * age) ** 1.25
        reach = 123 * min(1, age * 5) ** .75
        sweep = angle + (beam - 1.5) * 4 * age
        glow.polygon(ribbon(sweep, reach, 6, 17), fill=(93, 164, 255, round(135 * power)))
        for color_index, color in enumerate(SPECTRUM):
            offset = (color_index - 3) * (3.3 + 2 * age)
            rays.polygon(ribbon(sweep, reach, .45, 1.9, offset), fill=(*color, round(205 * power)))
        rays.polygon(ribbon(sweep, reach, .85, 1.35), fill=(222, 251, 255, round(245 * power)))
    return Image.alpha_composite(fog.filter(ImageFilter.GaussianBlur(5)), bands.filter(ImageFilter.GaussianBlur(.65)))
