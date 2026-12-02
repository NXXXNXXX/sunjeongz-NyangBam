"""The shared desktop, speech, companion and photo preferences window."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QScrollArea, QSpinBox, QTabWidget, QVBoxLayout, QWidget,
)

from pet_assets import NAMES, PETS


TITLE = "兔鹿小屋 · 设置"
TABS = {"desktop": "桌面", "speech": "气泡与彩蛋", "companion": "桌面陪伴与报时", "photos": "照片"}
FREQUENCIES = {"off": "关闭", "low": "较少", "normal": "标准", "high": "较多"}
BOUNDS = {"screen": "整个屏幕", "near": "当前位置附近", "taskbar": "任务栏附近"}


def _panel():
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(13, 10, 15, 12)
    layout.setSpacing(10)
    return page, layout


def _scroll(contents):
    area = QScrollArea()
    contents.setObjectName("preferencePage")
    contents.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
    area.setStyleSheet("QWidget#preferencePage { background: #fff9f1; }")
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setWidget(contents)
    return area


def _group(layout, title):
    group = QGroupBox(title)
    form = QFormLayout(group)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    form.setSpacing(8)
    layout.addWidget(group)
    return form


def _help(parent_layout, message):
    label = QLabel(message)
    label.setWordWrap(True)
    label.setStyleSheet("color: #805f67;")
    if isinstance(parent_layout, QFormLayout):
        parent_layout.addRow(label)
    else:
        parent_layout.addWidget(label)


def _choose(form, label, key, choices, current, apply):
    widget = QComboBox()
    widget.setObjectName(key)
    for value, text in choices.items():
        widget.addItem(text, value)
    widget.setCurrentIndex(max(0, widget.findData(current)))
    widget.currentIndexChanged.connect(lambda _: apply(widget.currentData()))
    form.addRow(label, widget)
    return widget


def _check(form, label, key, current, apply):
    widget = QCheckBox(label)
    widget.setObjectName(key)
    widget.setChecked(bool(current))
    widget.clicked.connect(apply)
    form.addRow(widget)
    return widget


def _number(form, label, key, current, limits, suffix, apply):
    widget = QSpinBox()
    widget.setObjectName(key)
    widget.setRange(*limits)
    widget.setSuffix(suffix)
    try:
        widget.setValue(int(current))
    except (TypeError, ValueError, OverflowError):
        widget.setValue(limits[0])
    widget.valueChanged.connect(apply)
    form.addRow(label, widget)
    return widget


def _toggle_to(cottage, key, enabled):
    if bool(cottage.settings.get(key)) != enabled:
        cottage.toggle(key)


def _desktop(cottage):
    page, layout = _panel()
    settings = cottage.settings
    appearance = _group(layout, "桌宠显示")
    _choose(appearance, "显示角色", "mode", {"both": "两只一起", **NAMES},
            settings.get("mode", "both"), cottage.set_mode)
    _choose(appearance, "桌宠大小", "zoom", {size: f"{size:g} ×" for size in (0.75, 1, 1.25, 1.5, 2, 2.5, 3)},
            cottage.zoom, cottage.set_zoom)
    _check(appearance, "桌宠置顶", "pinned", settings.get("pinned", True),
           lambda enabled: _toggle_to(cottage, "pinned", enabled))
    startup = _check(appearance, "登录 Windows 后启动", "autorun", cottage.autorun(), lambda _: None)

    def update_startup(enabled):
        if not cottage.autorun(enabled):
            startup.setChecked(cottage.autorun())
            QMessageBox.warning(page, "启动设置", "Windows 未保存这次更改。")

    startup.clicked.connect(update_startup)

    motion = _group(layout, "自动走动")
    _check(motion, "允许桌宠自动走动", "stroll", settings.get("stroll", True),
           lambda enabled: _toggle_to(cottage, "stroll", enabled))
    _choose(motion, "默认活动范围", "bounds", BOUNDS, settings.get("bounds", "screen"),
            lambda value: cottage.change_setting("bounds", value))
    roles = QHBoxLayout()
    layout.addLayout(roles)
    for pet in PETS:
        role = _group(roles, NAMES[pet])
        stroll, bounds = f"stroll_{pet}", f"bounds_{pet}"
        _check(role, "允许自动走动", stroll, settings.get(stroll, True),
               lambda enabled, key=stroll: cottage.change_setting(key, enabled))
        _choose(role, "活动范围", bounds, {"inherit": "跟随默认范围", **BOUNDS},
                settings.get(bounds, "inherit"), lambda value, key=bounds: cottage.change_setting(key, value))
    layout.addStretch()
    return page


def _speech(cottage):
    page, layout = _panel()
    settings = cottage.settings

    def change(key):
        return lambda value: cottage.change_setting(key, value)

    schedule = _group(layout, "主动说话与彩蛋")
    _check(schedule, "显示自动气泡", "bubbles", settings.get("bubbles", True),
           lambda enabled: _toggle_to(cottage, "bubbles", enabled))
    _choose(schedule, "随机聊天频率", "speech_frequency", FREQUENCIES,
            settings.get("speech_frequency", "low"), change("speech_frequency"))
    _choose(schedule, "事件和学习提醒", "scheduled_speech_frequency", FREQUENCIES,
            settings.get("scheduled_speech_frequency", "normal"), change("scheduled_speech_frequency"))
    _help(schedule, "事件和学习提醒是自动出现的台词，点击娃娃的回应可单独设置。")
    _check(schedule, "允许自动双人互动", "auto_duo", settings.get("auto_duo", True),
           lambda enabled: _toggle_to(cottage, "auto_duo", enabled))
    _choose(schedule, "彩蛋与随机举图", "frequency", FREQUENCIES,
            settings.get("frequency", "normal"), cottage.set_frequency)
    _check(schedule, "点击娃娃时显示回应", "interaction_bubbles",
           settings.get("interaction_bubbles", True), change("interaction_bubbles"))
    _choose(schedule, "免打扰时屏蔽", "mute_scope", {"all": "所有气泡", "automatic": "只屏蔽自动气泡"},
            settings.get("mute_scope", "automatic"), change("mute_scope"))
    _help(schedule, "这项选择只在免打扰开启时生效。「所有气泡」也会隐藏你点击娃娃时的回应。")

    appearance = _group(layout, "气泡显示")
    reveal = _check(appearance, "文字逐字出现", "bubble_typewriter",
                    settings.get("bubble_typewriter", True), change("bubble_typewriter"))
    speed = _number(appearance, "打字速度", "bubble_speed", settings.get("bubble_speed", 28),
                    (6, 72), " 字/秒", change("bubble_speed"))
    speed.setEnabled(reveal.isChecked())
    reveal.toggled.connect(speed.setEnabled)
    _number(appearance, "停留时长", "bubble_seconds", settings.get("bubble_seconds", 4),
            (2, 20), " 秒", change("bubble_seconds"))
    _number(appearance, "自动气泡最短间隔", "bubble_gap", settings.get("bubble_gap", 12),
            (0, 120), " 秒", change("bubble_gap"))
    _number(appearance, "同时显示上限", "bubble_limit", settings.get("bubble_limit", 1),
            (1, 2), " 个", change("bubble_limit"))
    _number(appearance, "文字大小", "bubble_font_size", settings.get("bubble_font_size", 10),
            (8, 16), " pt", change("bubble_font_size"))
    _number(appearance, "气泡不透明度", "bubble_opacity", settings.get("bubble_opacity", 100),
            (50, 100), "%", change("bubble_opacity"))
    _choose(appearance, "语录语言", "language",
            {"zh": "中文", "ko": "한국어", "en": "English", "mix": "中文 + 随机韩语"},
            settings.get("language", "zh"), change("language"))
    actions = QHBoxLayout()
    for label, action in (("试一个气泡", cottage.preview_bubble), ("编辑语录", cottage.open_dialogue)):
        button = QPushButton(label)
        button.clicked.connect(action)
        actions.addWidget(button)
    appearance.addRow(actions)
    layout.addStretch()
    return page


def _embedded(widget):
    page, layout = _panel()
    layout.addWidget(widget)
    layout.addStretch()
    return page


def open_preferences(cottage, tab=None):
    """Show a single settings window, switching tabs when opened from shortcuts."""
    current = cottage.dialogs.get(TITLE)
    if current is not None:
        if tab in TABS:
            current.tabs.setCurrentIndex(tuple(TABS).index(tab))
        current.show()
        current.raise_()
        current.activateWindow()
        return current

    dialog = QDialog()
    dialog.setWindowTitle(TITLE)
    dialog.setStyleSheet("""
        QTabWidget::pane { border: 1px solid #ead1c3; border-radius: 7px; background: #fff9f1; }
        QTabBar::tab { background: #f7e7db; border: 1px solid #ead1c3;
                      border-radius: 6px; margin-right: 3px; padding: 6px 12px; }
        QTabBar::tab:selected { background: #f1dced; font-weight: 650; }
    """)
    screen = cottage.app.primaryScreen()
    if screen is not None:
        area = screen.availableGeometry()
        dialog.resize(min(660, max(360, area.width() - 48)), min(620, max(350, area.height() - 55)))
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(13, 9, 13, 12)
    title = QLabel("小屋设置")
    title.setProperty("hero", True)
    layout.addWidget(title)
    tabs = QTabWidget()
    tabs.setDocumentMode(False)
    tabs.setElideMode(Qt.TextElideMode.ElideNone)
    tabs.setUsesScrollButtons(True)
    dialog.tabs = tabs
    pages = {
        "desktop": _desktop(cottage), "speech": _speech(cottage),
        "companion": _embedded(cottage.companion.settings_widget(cottage.announce_hour)),
        "photos": _embedded(cottage.study.photo_settings_widget()),
    }
    for key, label in TABS.items():
        tabs.addTab(_scroll(pages[key]), label)
    tabs.setCurrentIndex(tuple(TABS).index(tab) if tab in TABS else 0)
    layout.addWidget(tabs, 1)
    footer = QHBoxLayout()
    footer.addStretch()
    finish = QPushButton("完成")
    finish.clicked.connect(dialog.accept)
    footer.addWidget(finish)
    layout.addLayout(footer)
    cottage.show_dialog(dialog)
    return dialog
