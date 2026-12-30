"""Snow falling down both vertical sides of each seven-segment digit."""

from random import uniform

from src.led.controller import LEDController

SNOW_DURATION = 20

# Top to bottom. Negative segment numbers reverse the local LED order.
TRACKS = ((3, 4), (-1, -6))
WHITE = (115, 145, 135)  # R, B, G on this strip


class Snowfall:
    def __init__(self, led: LEDController):
        self.led = led
        self.flakes = []
        # Two flakes per vertical track, with independent speeds and spacing.
        for pos in range(led.SYMBOL_POSITIONS):
            for track in TRACKS:
                for phase in (0, 0.5):
                    self.flakes.append((pos, track, phase + uniform(0, 0.2), uniform(2.1, 4.2)))

    def draw(self, elapsed: float) -> None:
        size = self.led.config.leds_per_segment
        height = 2 * size
        fade = min(1.0, max(0.0, SNOW_DURATION - elapsed))
        points = {}
        for pos, track, phase, period in self.flakes:
            head = (elapsed / period + phase) % 1 * (height + 8)
            # Blend adjacent pixels and leave a short dim tail above the head.
            for y in range(max(0, int(head) - 3), min(height, int(head) + 2)):
                distance = head - y
                light = 1 + distance if distance < 0 else 0.4 ** distance
                segment = track[y // size]
                index = y % size if segment > 0 else size - 1 - y % size
                key = (pos, abs(segment), index)
                points[key] = max(points.get(key, 0), light * fade)

        self.led.show_points({
            key: tuple(round(channel * light) for channel in WHITE)
            for key, light in points.items()
        })
