from __future__ import annotations

import json
import math
import os
import random
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable
from uuid import uuid4

from PySide6.QtCore import QDate, QObject, QSignalBlocker, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QColorSpace, QFont, QImage, QImageIOHandler, QImageReader, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QProgressBar, QPushButton, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)


TONY = 'tonyangduck'
URAK = 'urakbam'
MODE_NAMES = {'both': '兔喵鸭和乌拉鹿', TONY: '兔喵鸭', URAK: '乌拉鹿'}
PHOTOS_ROOT = Path.home() / 'Pictures' / 'NyangBam'
PHOTO_DEFAULTS = {
    'root': str(PHOTOS_ROOT),
    TONY: str(PHOTOS_ROOT / '4 parkwonbin'),
    URAK: str(PHOTOS_ROOT / '3 jungsungchan'),
    'duo': str(PHOTOS_ROOT / '34 sungbin'),
    'frame': 'auto', 'size': 176, 'seconds': 5,
}
PHOTO_MIN_SIZE = 48
PHOTO_MAX_SIZE = 300
PHOTO_RENDER_SCALE = 2.0
TIMER_DEFAULTS = {
    'focus': 25, 'short_break': 5, 'long_break': 15,
    'long_every': 4, 'cycle': False, 'sound': True, 'task': '',
    'exam': '', 'exam_reminders': False,
}
EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif', '.tif', '.tiff', '.avif', '.heic', '.heif'}
FRAME_NAMES = {'auto': '随机样式', 'polaroid': '拍立得', 'frame': '小相框', 'poster': '小海报', 'card': '应援小卡'}


def bounded(value, fallback, minimum, maximum):
    try:
        return min(maximum, max(minimum, int(value)))
    except (TypeError, ValueError, OverflowError):
        return fallback


def duration_text(seconds):
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f'{hours} 小时 {minutes} 分钟'
    if minutes:
        return f'{minutes} 分钟 {seconds} 秒' if seconds else f'{minutes} 分钟'
    return f'{seconds} 秒'


def combo(items, current):
    widget = QComboBox()
    for value, label in items.items():
        widget.addItem(label, value)
    index = widget.findData(current)
    if index >= 0:
        widget.setCurrentIndex(index)
    return widget


def spin(value, fallback, minimum, maximum, suffix=''):
    widget = QSpinBox()
    widget.setRange(minimum, maximum)
    widget.setSuffix(suffix)
    widget.setValue(bounded(value, fallback, minimum, maximum))
    return widget


def heading(text):
    label = QLabel(text)
    label.setStyleSheet('font-size: 21px; font-weight: 700; color: #704743;')
    return label


def fit_size(size, limit):
    fitted = size.scaled(QSize(limit, limit), Qt.AspectRatioMode.KeepAspectRatio)
    return QSize(max(1, fitted.width()), max(1, fitted.height()))


class Study(QObject):
    def __init__(self, root: Path, settings: dict, save: Callable[[], None],
                 on_phase: Callable[[str], None], on_complete: Callable[[str], None]):
        super().__init__()
        self.root = Path(root)
        self.settings = settings
        self.save = save
        self.on_phase = on_phase
        self.on_complete = on_complete
        self.on_companions = None
        self.options = self._options('pomodoro', TIMER_DEFAULTS)
        self.photos = self._options('photos', PHOTO_DEFAULTS)
        self.photos.pop('style', None)
        self.photos.pop('pixel_detail', None)
        self.photos['size'] = bounded(self.photos.get('size'), PHOTO_DEFAULTS['size'], PHOTO_MIN_SIZE, PHOTO_MAX_SIZE)
        self.photos['seconds'] = bounded(self.photos.get('seconds'), PHOTO_DEFAULTS['seconds'], 2, 30)
        self.history_path = self.root / 'study-history.json'
        self.history = self._load_history()
        self._scan_cache = {}
        self._windows = {}
        self._mode_widget = None
        self._timer_widgets = None
        self._last_display = None
        self.phase = 'idle'
        self.running = False
        self.seconds_total = 0
        self.deadline = 0.0
        self.remaining = 0.0
        self.task = ''
        self.session_id = ''
        self.is_long_break = False
        self.rounds = 0
        self._restore()
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self._tick)
        if self.running:
            self.timer.start()

    def _options(self, key, defaults):
        existing = self.settings.get(key)
        result = {**defaults, **existing} if isinstance(existing, dict) else dict(defaults)
        self.settings[key] = result
        return result

    def _load_history(self):
        try:
            rows = json.loads(self.history_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return []
        if isinstance(rows, dict):
            rows = rows.get('sessions')
        if not isinstance(rows, list):
            return []
        result = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            try:
                datetime.fromisoformat(row['ended'])
                seconds = int(row['seconds'])
                if seconds > 0:
                    result.append({'ended': row['ended'], 'seconds': seconds, 'id': str(row.get('id', '')),
                                   'task': str(row.get('task', '')),
                                   'completed': bool(row.get('completed', True))})
            except (KeyError, TypeError, ValueError):
                continue
        return result

    def _restore(self):
        state = self.options.get('state')
        if not isinstance(state, dict) or state.get('phase') not in ('focus', 'break'):
            return
        self.phase = state['phase']
        self.seconds_total = bounded(state.get('total'), 1500, 1, 36000)
        self.remaining = float(bounded(state.get('remaining'), self.seconds_total, 0, self.seconds_total))
        self.is_long_break = bool(state.get('long'))
        self.task = str(state.get('task', ''))[:80]
        self.session_id = str(state.get('id') or uuid4().hex)
        self.rounds = bounded(state.get('rounds'), 0, 0, 1000000)
        try:
            wall_deadline = float(state.get('wall_deadline') or 0)
        except (ValueError, TypeError, OverflowError):
            wall_deadline = 0
        if wall_deadline > 0 and math.isfinite(wall_deadline):
            self.running = True
            self.deadline = time.monotonic() + min(self.seconds_total, wall_deadline - time.time())

    @property
    def active(self):
        return self.phase != 'idle'

    @property
    def seconds_left(self):
        time_left = self.deadline - time.monotonic() if self.running else self.remaining
        return max(0, math.ceil(time_left))

    def _persist(self):
        if self.active:
            self.options['state'] = {
                'phase': self.phase, 'total': self.seconds_total, 'remaining': self.seconds_left,
                'task': self.task, 'long': self.is_long_break, 'rounds': self.rounds, 'id': self.session_id,
                'wall_deadline': time.time() + self.deadline - time.monotonic() if self.running else 0,
            }
        else:
            self.options.pop('state', None)
        self.save()

    def start(self, minutes=None):
        if self.active:
            return
        length = bounded(minutes if minutes is not None else self.options.get('focus'), 25, 1, 600)
        self._begin('focus', length)

    def start_break(self, long=False):
        if self.active:
            return
        key = 'long_break' if long else 'short_break'
        self._begin('break', bounded(self.options.get(key), TIMER_DEFAULTS[key], 1, 600), long)

    def _begin(self, phase, minutes, long=False):
        self.phase = phase
        self.running = True
        self.is_long_break = long
        self.seconds_total = minutes * 60
        self.session_id = uuid4().hex
        self.remaining = float(self.seconds_total)
        self.deadline = time.monotonic() + self.remaining
        if phase == 'focus':
            self.task = str(self.options.get('task', '')).strip()[:80]
        self.timer.start()
        self._persist()
        self._refresh_timer()
        self.on_phase(phase)

    def toggle_pause(self):
        if not self.active:
            return
        if self.running:
            if self.seconds_left == 0:
                self._tick()
                return
            self.remaining = max(0.0, self.deadline - time.monotonic())
            self.running = False
            self.timer.stop()
        else:
            self.running = True
            self.deadline = time.monotonic() + self.remaining
            self.timer.start()
        self._persist()
        self._refresh_timer()

    def end(self):
        if self.running and self.seconds_left == 0:
            self._tick()
            return
        if self.phase == 'focus':
            seconds = self.seconds_total - self.seconds_left
            if seconds:
                self._record(seconds, completed=False)
        if self.active:
            self._idle()

    def reset(self):
        if not self.active:
            return
        self.remaining = float(self.seconds_total)
        self.deadline = time.monotonic() + self.remaining
        self._persist()
        self._refresh_timer()

    def _record(self, seconds, completed):
        if any(row.get('id') == self.session_id for row in self.history):
            return
        row = {'ended': datetime.now().astimezone().isoformat(timespec='seconds'), 'seconds': seconds,
               'task': self.task, 'completed': completed, 'id': self.session_id}
        self.history.append(row)
        temporary = self.history_path.with_suffix('.tmp')
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps({'version': 1, 'sessions': self.history},
                                            ensure_ascii=False, indent=2), encoding='utf-8')
            temporary.replace(self.history_path)
        except OSError:
            # Keep the current session usable and make the write failure visible in the log view.
            self._history_write_error = True
        else:
            self._history_write_error = False
        if 'history' in self._windows:
            self._populate_history()

    def _idle(self):
        self.phase = 'idle'
        self.running = False
        self.timer.stop()
        self._persist()
        self._refresh_timer()
        self.on_phase('idle')

    def _tick(self):
        if self.running and self.seconds_left == 0:
            phase = self.phase
            if phase == 'focus':
                self._record(self.seconds_total, completed=True)
                self.rounds += 1
            if self.options.get('sound') and not self.settings.get('dnd'):
                QApplication.beep()
            if self.options.get('cycle'):
                if phase == 'focus':
                    every = bounded(self.options.get('long_every'), 4, 1, 20)
                    long = self.rounds % every == 0
                    key = 'long_break' if long else 'short_break'
                    self._begin('break', bounded(self.options.get(key), TIMER_DEFAULTS[key], 1, 600), long)
                else:
                    self._begin('focus', bounded(self.options.get('focus'), 25, 1, 600))
            else:
                self._idle()
            self.on_complete(phase)
        else:
            self._refresh_timer()

    def _dialog(self, key, title, width=500):
        current = self._windows.get(key)
        if current is not None:
            current.showNormal()
            current.raise_()
            current.activateWindow()
            return None
        current = QDialog()
        current.setWindowTitle(title + ' · 兔鹿小屋')
        current.setMinimumWidth(width)
        current.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        current.finished.connect(lambda _result: self._windows.pop(key, None))
        self._windows[key] = current
        return current

    def open_timer(self):
        dialog = self._dialog('timer', '小屋番茄钟')
        if dialog is None:
            self._refresh_timer()
            return
        layout = QVBoxLayout(dialog)
        layout.addWidget(heading('小屋番茄钟'))
        time_label = QLabel()
        time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        time_label.setFont(QFont('Consolas', 38, QFont.Weight.Bold))
        time_label.setStyleSheet('color: #67484e; padding: 8px;')
        phase_label = QLabel()
        phase_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        progress = QProgressBar()
        progress.setTextVisible(False)
        progress.setFixedHeight(9)
        progress.setStyleSheet('QProgressBar { background: #eddbd2; border: 0; border-radius: 4px; }'
                               'QProgressBar::chunk { background: #c38798; border-radius: 4px; }')
        layout.addWidget(time_label)
        layout.addWidget(phase_label)
        layout.addWidget(progress)
        task = QLineEdit(str(self.options.get('task', '')))
        task.setPlaceholderText('例如：韩语复习、读完一章')
        task.setMaxLength(80)
        mode = combo(MODE_NAMES, self.settings.get('mode', 'both'))
        self._mode_widget = mode
        focus = spin(self.options.get('focus'), 25, 1, 600, ' 分钟')
        short_break = spin(self.options.get('short_break'), 5, 1, 600, ' 分钟')
        long_break = spin(self.options.get('long_break'), 15, 1, 600, ' 分钟')
        every = spin(self.options.get('long_every'), 4, 1, 20, ' 轮')
        cycle = QCheckBox('自动继续下一段')
        cycle.setChecked(bool(self.options.get('cycle')))
        sound = QCheckBox('结束时响铃')
        sound.setChecked(bool(self.options.get('sound')))
        options = QFormLayout()
        options.addRow('学习任务', task)
        options.addRow('陪伴角色', mode)
        presets = QHBoxLayout()
        for minutes in (25, 45, 60):
            button = QPushButton(str(minutes) + ' 分钟')
            button.clicked.connect(lambda _checked, value=minutes: focus.setValue(value))
            presets.addWidget(button)
        options.addRow('专注预设', presets)
        options.addRow('专注时长', focus)
        options.addRow('短休息', short_break)
        options.addRow('长休息', long_break)
        options.addRow('长休息间隔', every)
        buttons = QHBoxLayout()
        buttons.addWidget(cycle)
        buttons.addWidget(sound)
        options.addRow(buttons)
        layout.addLayout(options)

        def save_fields():
            self.options.update(focus=focus.value(), short_break=short_break.value(), long_break=long_break.value(),
                                long_every=every.value(), cycle=cycle.isChecked(), sound=sound.isChecked(),
                                task=task.text().strip())
            self.save()
            self._refresh_timer()

        def set_mode():
            if self.on_companions:
                self.on_companions(mode.currentData())

        task.editingFinished.connect(save_fields)
        for widget in (focus, short_break, long_break, every):
            widget.valueChanged.connect(save_fields)
        for widget in (cycle, sound):
            widget.toggled.connect(save_fields)
        mode.currentIndexChanged.connect(set_mode)
        start = QPushButton('开始专注')
        start.clicked.connect(lambda: (save_fields(), set_mode(), self.start()))
        pause = QPushButton('暂停')
        pause.clicked.connect(self.toggle_pause)
        reset = QPushButton('重置')
        reset.clicked.connect(self.reset)
        end = QPushButton('结束')
        end.clicked.connect(self.end)
        actions = QHBoxLayout()
        for widget in (start, pause, reset, end):
            actions.addWidget(widget)
        layout.addLayout(actions)
        extras = QHBoxLayout()
        short = QPushButton('开始短休息')
        short.clicked.connect(lambda: self.start_break())
        long = QPushButton('开始长休息')
        long.clicked.connect(lambda: self.start_break(long=True))
        records = QPushButton('学习记录')
        records.clicked.connect(self.open_history)
        for widget in (short, long, records):
            extras.addWidget(widget)
        layout.addLayout(extras)
        self._timer_widgets = (time_label, phase_label, progress, start, pause, reset, end, short, long)
        dialog.finished.connect(self._clear_timer_widgets)
        self._refresh_timer()
        dialog.show()

    def _clear_timer_widgets(self):
        self._timer_widgets = None
        self._mode_widget = None
        self._last_display = None

    def sync_mode(self):
        if self._mode_widget is None:
            return
        mode = self._mode_widget.findData(self.settings.get('mode', 'both'))
        if mode >= 0:
            with QSignalBlocker(self._mode_widget):
                self._mode_widget.setCurrentIndex(mode)

    def _refresh_timer(self):
        if self._timer_widgets is None:
            return
        remaining = self.seconds_left if self.active else bounded(self.options.get('focus'), 25, 1, 600) * 60
        snapshot = self.phase, self.running, remaining, self.seconds_total, self.task, self.is_long_break
        if snapshot == self._last_display:
            return
        self._last_display = snapshot
        clock, phase, progress, start, pause, reset, end, short, long = self._timer_widgets
        minutes, seconds = divmod(remaining, 60)
        clock.setText(f'{minutes:02d}:{seconds:02d}')
        if self.phase == 'focus':
            label = self.task or '一起专注吧～'
        elif self.phase == 'break':
            label = '长休息 · 来喝一点水吧～' if self.is_long_break else '短休息 · 伸个懒腰吧～'
        else:
            label = '准备好就一起开始吧～'
        phase.setText(label if self.running or not self.active else label + ' · 已暂停')
        total = self.seconds_total if self.active else remaining
        progress.setRange(0, total)
        progress.setValue(total - remaining)
        for button in (start, short, long):
            button.setEnabled(not self.active)
        for button in (pause, reset, end):
            button.setEnabled(self.active)
        pause.setText('继续' if self.active and not self.running else '暂停')

    def exam_message(self, today=None):
        today = today or date.today()
        try:
            remaining = (date.fromisoformat(str(self.options.get('exam', ''))) - today).days
        except ValueError:
            return ''
        if remaining < 0:
            return '考试日已过'
        return '今天是考试日，别忘了深呼吸～' if remaining == 0 else f'距离考试还有 {remaining} 天'

    def exam_reminder(self):
        today = date.today().isoformat()
        if (not self.options.get('exam_reminders') or self.options.get('exam_reminded') == today
                or self.settings.get('dnd')):
            return ''
        message = self.exam_message()
        if not message or message == '考试日已过':
            return ''
        self.options['exam_reminded'] = today
        self.save()
        return message

    def open_history(self):
        dialog = self._dialog('history', '学习记录', 610)
        if dialog is None:
            self._populate_history()
            return
        layout = QVBoxLayout(dialog)
        layout.addWidget(heading('小屋学习记录'))
        summary = QLabel()
        summary.setWordWrap(True)
        layout.addWidget(summary)
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(['日期和时间', '学习任务', '学习时长', '结果'])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(0, 145)
        table.verticalHeader().hide()
        layout.addWidget(table)
        exam = QCheckBox('设置考试倒计时')
        day = QDateEdit(QDate.currentDate())
        day.setDisplayFormat('yyyy-MM-dd')
        day.setCalendarPopup(True)
        exam_date = QDate.fromString(str(self.options.get('exam', '')), Qt.DateFormat.ISODate)
        if exam_date.isValid():
            day.setDate(exam_date)
            exam.setChecked(True)
        reminders = QCheckBox('每日第一次打开小屋时提醒')
        reminders.setChecked(bool(self.options.get('exam_reminders')))
        countdown = QLabel()

        def save_exam():
            self.options['exam'] = day.date().toString(Qt.DateFormat.ISODate) if exam.isChecked() else ''
            self.options['exam_reminders'] = reminders.isChecked()
            self.save()
            day.setEnabled(exam.isChecked())
            reminders.setEnabled(exam.isChecked())
            countdown.setText(self.exam_message())

        save_exam()
        exam.toggled.connect(save_exam)
        day.dateChanged.connect(save_exam)
        reminders.toggled.connect(save_exam)
        exam_row = QHBoxLayout()
        exam_row.addWidget(exam)
        exam_row.addWidget(day)
        exam_row.addWidget(countdown, 1)
        layout.addLayout(exam_row)
        layout.addWidget(reminders)
        self._history_widgets = summary, table
        dialog.finished.connect(lambda: setattr(self, '_history_widgets', None))
        self._populate_history()
        dialog.resize(650, 410)
        dialog.show()

    def _populate_history(self):
        summary, table = self._history_widgets
        now = date.today()
        monday = now - timedelta(days=now.weekday())
        today = week = month = completed = 0
        ordered = sorted(self.history, key=lambda row: row['ended'], reverse=True)
        table.setRowCount(len(ordered))
        for index, row in enumerate(ordered):
            end = datetime.fromisoformat(row['ended']).astimezone()
            local = end.date()
            seconds = row['seconds']
            if local == now:
                today += seconds
            if monday <= local <= now:
                week += seconds
            if local.year == now.year and local.month == now.month and local <= now:
                month += seconds
            completed += int(row['completed'])
            values = (end.strftime('%Y-%m-%d %H:%M'), row['task'] or '未命名任务', duration_text(seconds),
                      '已完成' if row['completed'] else '提前结束')
            for column, value in enumerate(values):
                table.setItem(index, column, QTableWidgetItem(value))
        text = (f'今日 {duration_text(today)}   ·   本周 {duration_text(week)}   ·   '
                f'本月 {duration_text(month)}\n已完成 {completed} 轮番茄钟')
        if getattr(self, '_history_write_error', False):
            text += '\n学习记录暂时无法写入磁盘，本次记录仍保留在当前程序中。'
        summary.setText(text)

    def _scan(self, path_text):
        key = str(path_text).strip()
        if not key:
            return []
        now = time.monotonic()
        entry = self._scan_cache.get(key)
        if entry is not None and now - entry[0] < 15:
            return entry[1]
        files = []
        folders = [Path(key)]
        visited = 0
        while folders and len(files) < 10000 and visited < 2500:
            folder = folders.pop()
            visited += 1
            try:
                with os.scandir(folder) as children:
                    for child in children:
                        if child.is_dir(follow_symlinks=False):
                            target = Path(child.path)
                            if not getattr(target, 'is_junction', lambda: False)():
                                folders.append(target)
                        elif Path(child.name).suffix.lower() in EXTENSIONS and child.is_file(follow_symlinks=False):
                            files.append(Path(child.path))
                            if len(files) >= 10000:
                                break
            except (OSError, ValueError):
                continue
        self._scan_cache[key] = now, files
        return files

    def _read_photo(self, group, config):
        files = self._scan(config.get(group, ''))
        if not files:
            return QImage()
        max_size = bounded(config.get('size'), PHOTO_DEFAULTS['size'], PHOTO_MIN_SIZE, PHOTO_MAX_SIZE)
        for candidate in random.sample(files, min(20, len(files))):
            reader = QImageReader(str(candidate))
            reader.setAutoTransform(True)
            source_size = reader.size()
            if not source_size.isValid():
                continue
            max_source = max_size * 3
            if max(source_size.width(), source_size.height()) > max_source:
                if (source_size.width() * source_size.height() > 24_000_000
                        and not reader.supportsOption(QImageIOHandler.ImageOption.ScaledSize)):
                    continue
                reader.setScaledSize(fit_size(source_size, max_source))
            image = reader.read()
            if image.isNull():
                continue
            srgb = QColorSpace(QColorSpace.NamedColorSpace.SRgb)
            if image.colorSpace().isValid() and image.colorSpace() != srgb:
                image.convertToColorSpace(srgb)
            return self._decorate_photo(image, max_size, config.get('frame'))
        return QImage()

    @staticmethod
    def _decorate_photo(image, max_size, frame):
        if frame not in ('polaroid', 'frame', 'poster', 'card'):
            frame = random.choice(('polaroid', 'frame', 'poster', 'card'))
        frame_width = {'polaroid': 4, 'frame': 6, 'poster': 2, 'card': 4}[frame]
        frame_tail = {'polaroid': 13, 'frame': 6, 'poster': 2, 'card': 9}[frame]
        logical_bounds = QSize(max_size - frame_width * 2, max_size - frame_width - frame_tail)
        available_scale = max(image.width() / logical_bounds.width(), image.height() / logical_bounds.height())
        scale = max(1.0, min(PHOTO_RENDER_SCALE, available_scale))
        desired = QSize(round(logical_bounds.width() * scale), round(logical_bounds.height() * scale))
        photo = image
        if image.width() > desired.width() or image.height() > desired.height():
            photo = image.scaled(desired, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        width = round(frame_width * scale)
        tail = round(frame_tail * scale)
        output = QImage(photo.width() + width * 2, photo.height() + width + tail, QImage.Format.Format_ARGB32_Premultiplied)
        output.fill(QColor({'polaroid': '#fff4df', 'frame': '#ae7963', 'poster': '#fff7e6', 'card': '#f9dbe7'}[frame]))
        painter = QPainter(output)
        painter.setPen(QColor('#79554e'))
        painter.drawRect(output.rect().adjusted(0, 0, -1, -1))
        painter.drawImage(width, width, photo)
        if frame in ('polaroid', 'card') and output.width() > 17 * scale:
            unit = max(1, round(scale))
            y = output.height() - 6 * unit
            x = output.width() // 2
            color = QColor('#cc8294')
            painter.fillRect(x - 3 * unit, y - unit, 2 * unit, 2 * unit, color)
            painter.fillRect(x + unit, y - unit, 2 * unit, 2 * unit, color)
            painter.fillRect(x - 3 * unit, y + unit, 6 * unit, unit, color)
            painter.fillRect(x - 2 * unit, y + 2 * unit, 4 * unit, unit, color)
            painter.fillRect(x - unit, y + 3 * unit, 2 * unit, unit, color)
        painter.end()
        output.setDevicePixelRatio(scale)
        return output

    def choose_photos(self, mode: str, variant: str = 'auto') -> list[tuple[str, QImage]]:
        """Return already framed photos keyed by the visible character or 'both' for a shared card."""
        if variant in {'duo_hd', 'duo_pixel'}:
            image = self._read_photo('duo', self.photos)
            owner = mode if mode in (TONY, URAK) else 'both'
            return [(owner, image)] if not image.isNull() else []
        if mode in (TONY, URAK):
            image = self._read_photo(mode, self.photos)
            return [(mode, image)] if not image.isNull() else []
        pick = {TONY: TONY, URAK: URAK, 'duo': 'duo', 'duo_single': 'duo_single',
                'both': 'duo', 'separate': 'separate'}
        if variant == 'solo':
            order = [TONY, URAK]
            random.shuffle(order)
        elif variant in pick:
            order = [pick[variant]]
        else:
            order = [TONY, URAK, 'duo', 'duo_single', 'separate']
            random.shuffle(order)
        for group in order:
            if group == 'separate':
                images = [(pet, self._read_photo(pet, self.photos)) for pet in (TONY, URAK)]
                if all(not image.isNull() for _pet, image in images):
                    return images
            else:
                image = self._read_photo('duo' if group == 'duo_single' else group, self.photos)
                if not image.isNull():
                    owner = 'both' if group == 'duo' else group
                    if group == 'duo_single':
                        owner = random.choice((TONY, URAK))
                    return [(owner, image)]
        return []

    def open_photos(self):
        dialog = self._dialog('photos', '照片彩蛋设置', 580)
        if dialog is None:
            return
        layout = QVBoxLayout(dialog)
        layout.addWidget(self.photo_settings_widget(dialog.accept))
        dialog.show()

    def photo_settings_widget(self, on_saved=None):
        pane = QWidget()
        layout = QVBoxLayout(pane)
        layout.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        paths = {}

        def browse(key):
            path = QFileDialog.getExistingDirectory(pane, '选择本地图片文件夹', paths[key].text())
            if path:
                paths[key].setText(os.path.normpath(path))
                if key == 'root':
                    for group in (TONY, URAK, 'duo'):
                        paths[group].setText(str(Path(path) / Path(PHOTO_DEFAULTS[group]).name))

        for key, label in [('root', '照片根目录'), (TONY, '元彬照片'), (URAK, '成灿照片'), ('duo', '双人照片')]:
            field = QLineEdit(str(self.photos.get(key, '')))
            paths[key] = field
            button = QPushButton('选择…')
            button.clicked.connect(lambda _checked, selected=key: browse(selected))
            row = QHBoxLayout()
            row.addWidget(field, 1)
            row.addWidget(button)
            form.addRow(label, row)
        frame = combo(FRAME_NAMES, self.photos.get('frame'))
        size = spin(self.photos.get('size'), PHOTO_DEFAULTS['size'], PHOTO_MIN_SIZE, PHOTO_MAX_SIZE, ' px')
        seconds = spin(self.photos.get('seconds'), 5, 2, 30, ' 秒')
        form.addRow('相框样式', frame)
        form.addRow('展示大小', size)
        form.addRow('展示时间', seconds)
        layout.addLayout(form)
        note = QLabel('所有照片均以高清显示。相册中已有像素图时，会按原图展示。')
        note.setWordWrap(True)
        layout.addWidget(note)
        actions = QHBoxLayout()
        status = QLabel()
        save_button = QPushButton('保存照片设置')
        actions.addWidget(status, 1)
        actions.addWidget(save_button)
        layout.addLayout(actions)
        preview_group = combo({TONY: '元彬照片', URAK: '成灿照片', 'duo': '双人照片'}, 'duo')
        preview_button = QPushButton('随机预览')
        preview = QLabel('选一个相册，试试举图效果。')
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setWordWrap(True)
        preview.setMinimumHeight(145)
        preview.setFrameShape(QFrame.Shape.StyledPanel)
        preview_row = QHBoxLayout()
        preview_row.addWidget(preview_group, 1)
        preview_row.addWidget(preview_button)
        layout.addLayout(preview_row)
        layout.addWidget(preview)

        def config():
            return {**{key: field.text().strip() for key, field in paths.items()},
                    'frame': frame.currentData(), 'size': size.value(), 'seconds': seconds.value()}

        def show_preview():
            photo = self._read_photo(preview_group.currentData(), config())
            if photo.isNull():
                preview.clear()
                preview.setText('这个目录里暂时没有可读取的照片。可以选择其他文件夹。')
            else:
                preview.setPixmap(QPixmap.fromImage(photo))

        def save_photos():
            self.photos.update(config())
            self._scan_cache.clear()
            self.save()
            status.setText('照片设置已保存。')
            if on_saved is not None:
                on_saved()

        preview_button.clicked.connect(show_preview)
        save_button.clicked.connect(save_photos)
        return pane
