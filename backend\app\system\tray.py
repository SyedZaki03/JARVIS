import threading
import webbrowser
from typing import Optional
from app.core.logger import logger
from app.voice.wake_word import default_wake_word_engine

try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_PYSTRAY = True
except ImportError:
    HAS_PYSTRAY = False


class JarvisSystemTrayManager:
    """Windows System Tray Manager providing background tray presence."""

    def __init__(self):
        self.icon: Optional[Any] = None
        self._thread: Optional[threading.Thread] = None

    def _create_tray_icon_image(self, width: int = 64, height: int = 64):
        """Generates a futuristic cyan JARVIS core icon for the Windows system tray."""
        image = Image.new('RGBA', (width, height), (11, 15, 25, 255))
        dc = ImageDraw.Draw(image)
        # Outer ring
        dc.ellipse([4, 4, width - 4, height - 4], outline=(6, 182, 212, 255), width=3)
        # Inner glowing core
        dc.ellipse([18, 18, width - 18, height - 18], fill=(6, 182, 212, 255))
        return image

    def _on_open_dashboard(self, icon, item):
        logger.info("System Tray: Opening JARVIS Web Dashboard...")
        webbrowser.open("http://localhost:5173")

    def _on_toggle_listening(self, icon, item):
        if default_wake_word_engine.is_listening:
            default_wake_word_engine.stop_listening()
            logger.info("System Tray: Disabled Wake-Word Listening.")
        else:
            default_wake_word_engine.start_listening(lambda text: logger.info(f"WakeWord detected via tray: {text}"))
            logger.info("System Tray: Enabled Wake-Word Listening.")

    def _on_quit_app(self, icon, item):
        logger.info("System Tray: Quitting JARVIS Assistant...")
        default_wake_word_engine.stop_listening()
        if self.icon:
            self.icon.stop()

    def start_tray(self) -> bool:
        if not HAS_PYSTRAY:
            logger.warning("System Tray: pystray or Pillow library missing. System tray disabled.")
            return False

        try:
            image = self._create_tray_icon_image()
            menu = pystray.Menu(
                pystray.MenuItem("🖥️ Open JARVIS Dashboard", self._on_open_dashboard),
                pystray.MenuItem("🎙️ Toggle Wake-Word Listening", self._on_toggle_listening),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("❌ Quit JARVIS", self._on_quit_app)
            )

            self.icon = pystray.Icon("JARVIS", image, "JARVIS - Windows AI Assistant", menu)
            self._thread = threading.Thread(target=self.icon.run, daemon=True)
            self._thread.start()
            logger.info("System Tray presence initialized successfully.")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize system tray icon: {str(e)}")
            return False

    def stop_tray(self) -> None:
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass


tray_manager = JarvisSystemTrayManager()
