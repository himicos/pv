"""Real-time keystroke metrics collector using prompt_toolkit key bindings."""

import time


class KeystrokeCollector:
    """Tracks every keystroke event to compute prompting velocity metrics."""

    def __init__(self):
        self.start_time: float = time.time()
        self.first_key_time: float | None = None
        self.last_key_time: float | None = None
        self.end_time: float | None = None

        self.keystrokes: list[tuple[float, str]] = []  # (timestamp, event_type)
        self.char_count: int = 0
        self.backspaces: int = 0
        self.pauses: int = 0  # gaps > 1s between keystrokes
        self._last_ts: float | None = None

    def on_key(self, event_type: str = "char"):
        now = time.time()

        if self.first_key_time is None:
            self.first_key_time = now

        if event_type == "backspace":
            self.backspaces += 1
        else:
            self.char_count += 1

        # detect pauses (>1s gap)
        if self._last_ts is not None and (now - self._last_ts) > 1.0:
            self.pauses += 1

        self.keystrokes.append((now, event_type))
        self._last_ts = now
        self.last_key_time = now

    def finalize(self, text: str) -> dict:
        self.end_time = time.time()
        total_time = self.end_time - self.start_time
        ttfk = (self.first_key_time - self.start_time) if self.first_key_time else None
        typing_dur = (
            (self.last_key_time - self.first_key_time)
            if self.first_key_time and self.last_key_time
            else None
        )

        words = len(text.split()) if text.strip() else 0
        chars = len(text)

        # WPM based on typing duration only (excludes thinking time)
        if typing_dur and typing_dur > 0 and words > 0:
            wpm = (words / typing_dur) * 60
        else:
            wpm = 0.0

        wps = words / total_time if total_time > 0 else 0.0
        friction = self.backspaces / chars if chars > 0 else 0.0

        return {
            "ttfk": ttfk,
            "typing_dur": typing_dur,
            "total_time": total_time,
            "word_count": words,
            "char_count": chars,
            "backspaces": self.backspaces,
            "pause_count": self.pauses,
            "wpm": wpm,
            "wps": wps,
            "friction": friction,
            "prompt_text": text,
        }
