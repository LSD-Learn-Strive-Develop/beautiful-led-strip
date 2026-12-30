"""New Year frames for four 7-segment digits. Times are relative to midnight."""

import math
from datetime import datetime

from src.display.snow import Snowfall
from src.led.controller import LEDController
from src.led.symbols import RGB_COLORS

COUNTDOWN = 300
PREVIEW = 75
SNOW_START = 40
SHOW_END = 50  # Продолжительность снегопада 10с.
# Общее время анимации: 50с, чтобы при завершении успеть увидеть "00:00", вместо "00:01"

GREETING = "   ПУНК! С НОВЫМ ГОДОМ!!!   "

# The strip in this project uses red, blue, green channel order.
GOLD = (150, 0, 80)
ICE = (25, 115, 80)
PALETTE = (GOLD, ICE, (130, 45, 0), (0, 30, 120), (85, 125, 0))


def next_new_year(now: datetime) -> datetime:
    """Keep the current New Year until the show finishes."""
    start = datetime(now.year, 1, 1)
    if (now - start).total_seconds() < SHOW_END:
        return start
    return datetime(now.year + 1, 1, 1)


def dim(color, brightness):
    return tuple(round(channel * brightness) for channel in color)


def wave(t):
    # Horizontal centres of segments 1..7, in units of one digit width.
    x_centres = (1, 0.5, 0, 0, 0.5, 1, 0.5)
    radius = 2.7 * (t % 1.5) / 1.5
    for pos in range(4):
        for segment, x in enumerate(x_centres, 1):
            distance = abs(pos + x - 2)
            brightness = max(0, 1 - abs(distance - radius) / 0.7)
            yield pos, segment, dim(ICE if t < 1.5 else GOLD, brightness)


def fireworks(t):
    # Launch from the bottom, burst outwards and leave fading sparks.
    for pos in range(4):
        local = t - (0.4, 1.2, 0, 0.8)[pos]
        if local < 0:
            continue
        burst, age = divmod(local, 1.6)
        color = PALETTE[(int(burst) + pos) % len(PALETTE)]
        if age < 0.4:
            yield pos, 5 if age < 0.2 else 7, GOLD
            continue
        for segment, delay in enumerate((0.2, 0.32, 0.2, 0.1, 0.32, 0.1, 0), 1):
            fade = (age - 0.4 - delay) / 0.85
            if 0 <= fade < 1:
                yield pos, segment, dim(color, (1 - fade) ** 2)


class NewYearShow:
    def __init__(self, led: LEDController):
        self.led = led
        self.last_frame = None
        self.snow = Snowfall(led)

    async def draw(self, seconds_left: float, year: int):
        """Use absolute time so a slow frame never shifts the next stage."""
        if seconds_left > 0:
            remaining = math.ceil(seconds_left)
            minutes, seconds = divmod(remaining, 60)
            text = f"{minutes:02}{seconds:02}" if remaining > 60 else f"{remaining:04}"
            color = ICE
            if remaining <= 10:
                brightness = 1 - 0.7 * (remaining - seconds_left)
                color = dim(RGB_COLORS["Красный"], brightness)
            await self._text(text, color)
            return

        elapsed = -seconds_left
        if elapsed < 3:
            self.led.show_segments(wave(elapsed))
        elif elapsed < 8:
            count = min(4, 1 + int((elapsed - 3) / 0.5))
            await self._text(str(year)[:count].ljust(4), GOLD)
        elif elapsed < 25:
            step = int((elapsed - 8) * (len(GREETING) - 3) / 17)
            await self._text(GREETING[step:step + 4], PALETTE[step % len(PALETTE)])
        elif elapsed < SNOW_START:
            self.led.show_segments(fireworks(elapsed - 25))
        elif elapsed < SHOW_END:
            self.snow.draw(elapsed - SNOW_START)

    async def _text(self, text, color):
        if self.last_frame != (text, color):
            await self.led.show_frame(text, color)
            self.last_frame = (text, color)
