"""Custom prompt input with keystroke-level tracking via prompt_toolkit."""

from prompt_toolkit import PromptSession
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.formatted_text import HTML

from pv.metrics import KeystrokeCollector


def capture_prompt(collector: KeystrokeCollector) -> str | None:
    """Show a prompt and capture input with full keystroke tracking.

    Returns the prompt text, or None if cancelled.
    """
    bindings = KeyBindings()

    @bindings.add(Keys.Any)
    def _any_key(event):
        collector.on_key("char")
        event.current_buffer.insert_text(event.data)

    @bindings.add(Keys.Backspace)
    def _backspace(event):
        collector.on_key("backspace")
        event.current_buffer.delete_before_cursor()

    @bindings.add(Keys.ControlD)
    def _ctrl_d(event):
        buf = event.current_buffer
        if buf.text:
            buf.validate_and_handle()
        else:
            event.app.exit(result=None)

    session = PromptSession(
        message=HTML("<ansicyan><b>pv</b></ansicyan> <ansimagenta>></ansimagenta> "),
        key_bindings=bindings,
        multiline=False,
    )

    try:
        result = session.prompt()
        return result
    except (KeyboardInterrupt, EOFError):
        return None
