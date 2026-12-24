"""Puts the parts together: tray icon, one-second clock, window and lock."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import QLocale, QLockFile, QObject, QTimer, Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import APP_NAME, guard, system
from .config import Config, data_dir
from .engine import Engine
from .i18n import LANGUAGES, Translator
from .ui import motion, theme
from .ui.lock_screen import LockScreen
from .ui.main_window import MainWindow, clock
from .ui.scene import app_icon

TEST_SECONDS = 20


class App(QObject):
    def __init__(self, qt: QApplication, hidden: bool):
        super().__init__()
        self.qt = qt
        self.config = Config()
        self._first_run()
        self.engine = Engine(self.config)
        self.lock = LockScreen()
        self.lock.leave.connect(self.leave)
        self.window: MainWindow | None = None
        self.told_tray = False
        self.was_strict = self.config.strict_active()

        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.activated.connect(
            lambda why: self.open() if why != QSystemTrayIcon.ActivationReason.Context else None)
        self.tray.messageClicked.connect(self.open)
        self.menu = QMenu()
        self.tray.setContextMenu(self.menu)
        self.make_window()
        self.tray.show()

        # Windows is shutting down or signing out: never hold it up.
        qt.commitDataRequest.connect(self._let_windows_close, Qt.DirectConnection)
        guard.register_main()
        system.set_autostart(self.config["autostart"])
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.travel = QTimer(self, interval=2 * 3600 * 1000)
        self.travel.timeout.connect(self.follow)
        self.travel.start()
        QTimer.singleShot(15_000, self.follow)
        self.tick()
        if not self.lock.active and (not hidden or not self.config["location"]):
            self.open()

    def _first_run(self) -> None:
        c = self.config
        if not c["language"]:
            code = QLocale.system().name()[:2]
            c.set("language", code if code in LANGUAGES else "en")

    def make_window(self) -> None:
        self.apply_look()
        w = self.window = MainWindow(self.config, self.engine, self.t)
        w.changed.connect(self.setting_changed)
        w.language_chosen.connect(self.change_language, Qt.QueuedConnection)
        w.theme_chosen.connect(self.change_theme, Qt.QueuedConnection)
        w.strict_started.connect(self.strict_changed)
        w.test_wanted.connect(lambda: self.engine.start_test(TEST_SECONDS, time.monotonic()) or self.begin())
        w.closed_to_tray.connect(self.say_still_running)
        self.make_menu()
        self.qt.styleHints().colorSchemeChanged.connect(self.system_theme_changed)

    def apply_look(self) -> None:
        """Language direction, colours and movement, from the settings."""
        self.t = Translator(self.config["language"])
        self.qt.setLayoutDirection(Qt.RightToLeft if self.t.rtl else Qt.LeftToRight)
        chosen = self.config["theme"]
        theme.use(chosen == "dark" or (
            chosen == "auto" and self.qt.styleHints().colorScheme() == Qt.ColorScheme.Dark))
        motion.allow(self.config["animations"])
        self.qt.setStyleSheet(theme.style())

    def refresh_look(self) -> None:
        before = self.window.picture()      # taken before the colours change
        self.apply_look()
        self.window.change_look(self.t, before)
        self.make_menu()

    def change_theme(self, value: str) -> None:
        self.config.set("theme", value)
        self.refresh_look()

    def system_theme_changed(self, *_) -> None:
        if self.config["theme"] == "auto":
            self.refresh_look()

    def make_menu(self) -> None:
        self.menu.clear()
        self.menu.addAction(self.t("tray_open"), self.open)
        if self.config.strict_active():
            self.menu.addAction(self.t("tray_strict")).setEnabled(False)
        else:
            self.menu.addAction(self.t("tray_quit"), self.quit)

    def change_language(self, code: str) -> None:
        if code != self.t.language:
            self.config.set("language", code)
            self.refresh_look()

    def setting_changed(self, key: str) -> None:
        if key == "autostart":
            system.set_autostart(self.config["autostart"])
        elif key == "animations":
            motion.allow(self.config["animations"])

    def strict_changed(self) -> None:
        self.was_strict = self.config.strict_active()
        if self.was_strict:
            # The locks have to come back after a restart.
            self.config.data["autostart"] = True
            self.config.save()
            system.set_autostart(True)
            guard.ensure(self.config)
        self.make_menu()

    # -- every half second ---------------------------------------------------

    def tick(self) -> None:
        what = self.engine.tick(datetime.now(timezone.utc), time.monotonic())
        if what == "lock":
            self.begin()
        elif what == "unlock":
            self.end()
        elif what == "warn":
            self.warn()
        if self.lock.active:
            self.lock.set_remaining(self.engine.remaining())
        flag = data_dir() / "show.flag"
        if flag.exists():
            flag.unlink(missing_ok=True)
            self.open()
        second = int(time.monotonic())
        if second % 5 == 0:
            guard.ensure(self.config)
            self.window.refresh()
            if self.was_strict and not self.config.strict_active():
                self.strict_changed()
                self.window.rebuild()

    def follow(self) -> None:
        """Travelling: a new place gets its own prayer times."""
        if (self.config["location"] or {}).get("auto") and not self.lock.active:
            self.window.locate(quietly=True)

    def _name(self, lock) -> str:
        friday = lock.adhan.astimezone().weekday() == 4
        return "jumuah" if lock.prayer == "dhuhr" and friday else lock.prayer

    def warn(self) -> None:
        now = datetime.now(timezone.utc)
        k = self.engine.upcoming(now)[0]
        n = max(1, round((k.start - now).total_seconds() / 60))
        self.tray.showMessage(self.t("warn_title", prayer=self.t(self._name(k)), n=n),
                              self.t("warn_text"), app_icon(), 15000)

    def begin(self) -> None:
        k = self.engine.current
        if not k or self.lock.active:
            return
        self.window.hide()
        test = k.id.startswith("test/")
        self.lock.show(k.prayer, self._name(k), clock(k.end), self.t,
                       self.config["emergency_exit"], round((k.end - k.start).total_seconds()),
                       windows_lock=self.config["windows_lock"] and not test)
        self.lock.set_remaining(self.engine.remaining())

    def end(self) -> None:
        self.lock.hide()

    def leave(self) -> None:
        self.engine.leave()
        self.end()

    # -- window and tray -----------------------------------------------------

    def open(self) -> None:
        if self.lock.active:
            return
        w = self.window
        w.showNormal() if w.isMinimized() else w.show()
        w.raise_()
        w.activateWindow()

    def say_still_running(self) -> None:
        if not self.told_tray:
            self.told_tray = True
            self.tray.showMessage(self.t("tray_running"), self.t("tray_running_text"), app_icon(), 5000)

    def _let_windows_close(self, *_) -> None:
        self.window.quitting = True
        for w in self.lock.windows:
            w.closing = True

    def quit(self) -> None:
        if self.config.strict_active() or self.engine.current:
            return
        self._let_windows_close()
        self.tray.hide()
        self.qt.quit()


def run(argv: list[str]) -> int:
    only = QLockFile(str(data_dir() / "running.lock"))
    only.setStaleLockTime(0)
    if not only.tryLock(200):
        if "--hidden" not in argv:
            (data_dir() / "show.flag").touch()
        return 0
    qt = QApplication(argv)
    qt.setApplicationName(APP_NAME)
    qt.setStyle("Fusion")
    qt.setQuitOnLastWindowClosed(False)
    qt.setWindowIcon(app_icon())
    for f in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    qt.setFont(QFont(["IBM Plex Sans", "IBM Plex Sans Arabic", "Segoe UI"], 11))
    app = App(qt, "--hidden" in argv)  # noqa: F841 (keeps it alive)
    code = qt.exec()
    only.unlock()
    return code
