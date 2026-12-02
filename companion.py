import math
import sys
import time
import wave
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from companion_art import HEADPHONE_NAMES
from companion_signals import AudioMeter, KeyboardRhythm

STYLES = {"dance": "开心跳舞", "sway": "左右摇摆", "feet": "并排坐着晃脚", "listen": "戴耳机一起听"}
HEADPHONES = {**HEADPHONE_NAMES, "": "不戴耳机"}
DEFAULTS = dict(typing=False, audio=False, audio_dnd=True, action="sway", headphones="studio",
                clock=False, start_hour=8, end_hour=22, chime="original")


class Companion:
    def __init__(self, settings, root, sound, save):
        self.settings = settings
        options = settings.get("companion", {})
        self.options = {**DEFAULTS, **(options if isinstance(options, dict) else {})}
        self.root = root
        self.original_chime = sound
        self.save = save
        self.keyboard = KeyboardRhythm()
        self.meter = AudioMeter()
        self.key_enabled = self.audio_enabled = False
        self.next_audio = self.next_clock = 0.0
        self.last_audio = self.phase = self.last_activity = self.audio_peak = 0.0
        self.audio_hits = 0
        self.last_hour = None

    @property
    def custom_chime(self):
        return self.root / "hour_chime.wav"

    def change(self, key, value):
        self.options[key] = value
        self.settings["companion"] = self.options
        self.save()

    def headphones_for(self, pet):
        return self.options.get(f"headphones_{pet}", self.options["headphones"])

    def stop(self):
        if self.key_enabled:
            self.keyboard.stop()
            self.key_enabled = False
        if self.audio_enabled:
            self.meter.close()
            self.audio_enabled = False
        self.audio_hits = 0
        self.last_audio = self.audio_peak = 0.0

    def activity(self, now, suspended=False, focusing=False, quiet=False):
        typing_enabled = self.options["typing"] and not quiet
        audio_enabled = self.options["audio"] and (not quiet or self.options["audio_dnd"])
        if suspended or not (typing_enabled or audio_enabled):
            self.stop()
            return "", 0, ""
        dt = min(max(now - self.last_activity, 0), 0.2)
        self.last_activity = now
        if typing_enabled != self.key_enabled:
            if typing_enabled:
                self.keyboard.start()
            else:
                self.keyboard.stop()
            self.key_enabled = typing_enabled
        typing = self.keyboard.sample(now) if self.key_enabled else 0
        if audio_enabled:
            self.audio_enabled = True
            if now >= self.next_audio:
                self.next_audio = now + 0.18
                current = self.meter.sample(now)
                self.audio_peak = self.audio_peak * 0.6 + current * 0.4
                self.audio_hits = min(3, self.audio_hits + 1) if current >= 0.009 else 0
                if self.audio_hits >= 2:
                    self.last_audio = now
        elif self.audio_enabled:
            self.meter.close()
            self.audio_enabled = False
            self.audio_hits = 0
            self.last_audio = self.audio_peak = 0.0
        if self.last_audio and now - self.last_audio < 1.65:
            style = "listen" if focusing else self.options["action"]
            self.phase += dt * (5 + min(5.0, self.audio_peak * 22))
            return style, math.sin(self.phase), self.options["headphones"]
        if typing >= 0.06:
            self.phase += dt * (3 + 11 * typing)
            return "typing", math.sin(self.phase) * min(1, 0.3 + typing), ""
        return "", 0, ""

    def hourly(self, now, suspended=False, local=None):
        if not self.options["clock"] or now < self.next_clock:
            return None
        self.next_clock = now + 0.9
        local = local or datetime.now().astimezone()
        hour = local.hour
        occurrence = local.date(), hour
        if local.minute != 0 or local.second > 24 or occurrence == self.last_hour:
            return None
        self.last_hour = occurrence
        start, end = self.options["start_hour"], self.options["end_hour"]
        in_range = start <= hour <= end if start <= end else hour >= start or hour <= end
        return hour if in_range and not suspended else None

    def sound(self, style=None):
        if sys.platform != "win32":
            return
        import winsound
        mode = style if style is not None else self.options["chime"]
        if mode == "silent":
            return
        chime = self.custom_chime if mode == "custom" and self.custom_chime.is_file() else self.original_chime
        try:
            winsound.PlaySound(str(chime), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except (OSError, RuntimeError):
            pass

    def settings_widget(self, announce):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        title = QLabel("桌面陪伴")
        title.setProperty("hero", True)
        layout.addWidget(title)
        form = QFormLayout()
        layout.addLayout(form)

        def check(key, label):
            widget = QCheckBox(label)
            widget.setChecked(self.options[key])
            widget.toggled.connect(lambda enabled: self.change(key, enabled))
            form.addRow(widget)

        def combo(key, label, entries, fallback=None):
            widget = QComboBox()
            for code, text in entries.items():
                widget.addItem(text, code)
            widget.setCurrentIndex(max(0, widget.findData(self.options.get(key, fallback))))
            widget.currentIndexChanged.connect(lambda _: self.change(key, widget.currentData()))
            form.addRow(label, widget)
            return widget

        check("typing", "打字时坐下来，随敲击节奏点头")
        check("audio", "电脑播放声音时陪听")
        check("audio_dnd", "免打扰时仍随播放活动")
        combo("action", "播放时的动作", STYLES)
        combo("headphones_tonyangduck", "兔喵鸭的耳机", HEADPHONES, self.options["headphones"])
        combo("headphones_urakbam", "乌拉鹿的耳机", HEADPHONES, self.options["headphones"])
        check("clock", "整点报时")
        for key, label in (("start_hour", "开始报时（小时）"), ("end_hour", "结束报时（小时）")):
            widget = QSpinBox()
            widget.setRange(0, 23)
            widget.setValue(self.options[key])
            widget.valueChanged.connect(lambda value, name=key: self.change(name, value))
            form.addRow(label, widget)
        style = combo("chime", "报时音效", {"original": "小屋两声铃", "custom": "自选 WAV", "silent": "仅显示气泡"})
        row = QHBoxLayout()
        layout.addLayout(row)
        choose = QPushButton("选择音效…")
        test = QPushButton("试一次报时")
        row.addWidget(choose)
        row.addWidget(test)

        def choose_sound():
            filename, _ = QFileDialog.getOpenFileName(panel, "选择报时音效", "", "WAV 音效 (*.wav)")
            if not filename:
                return
            original = Path(filename)
            try:
                if original.stat().st_size > 8 * 1024 * 1024:
                    raise ValueError("请选择 8 MB 以内的音效。")
                with wave.open(str(original), "rb") as stream:
                    if stream.getnframes() <= 0 or stream.getnframes() > stream.getframerate() * 10:
                        raise ValueError("请使用不超过 10 秒的 WAV 音效。")
                temporary = self.custom_chime.with_suffix(".tmp")
                temporary.write_bytes(original.read_bytes())
                temporary.replace(self.custom_chime)
            except (OSError, EOFError, ValueError, wave.Error) as error:
                QMessageBox.warning(panel, "不能导入音效", str(error))
                return
            style.setCurrentIndex(style.findData("custom"))
            self.sound()

        choose.clicked.connect(choose_sound)
        test.clicked.connect(lambda: announce(datetime.now().hour, True))
        help_text = QLabel("打字只计敲击次数。陪听只读取播放音量。免打扰时会暂停打字陪伴和整点报时，可保留播放动作。")
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        layout.addStretch()
        return panel
