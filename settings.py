# -*- coding: utf-8 -*-
"""设置面板：基本信息、纪念日/生日、提醒、情话、开机自启。"""
import copy

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import config as cfgmod
import messages

SPEAKER_MAP = {"三花": "cat", "金毛": "dog", "我": None, "": None}


class SettingsDialog(QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.setWindowTitle(cfgmod.APP_NAME + " · 设置")
        self.resize(600, 540)
        self.orig = cfg
        self.cfg = copy.deepcopy(cfg)

        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs)
        tabs.addTab(self._build_basic(), "基本信息")
        tabs.addTab(self._build_dates(), "纪念日 & 生日")
        tabs.addTab(self._build_reminders(), "暖心提醒")
        tabs.addTab(self._build_notes(), "情话")

        self.autostart = QCheckBox("开机自动启动小暖")
        self.autostart.setChecked(cfgmod.is_autostart())
        layout.addWidget(self.autostart)

        btns = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    # ---------- Tab 1: 基本信息 ----------
    def _build_basic(self):
        w = QWidget()
        form = QFormLayout(w)
        self.her_name = QLineEdit(self.cfg["her_name"])
        self.my_name = QLineEdit(self.cfg["my_name"])
        self.together = QDateEdit()
        self.together.setCalendarPopup(True)
        self.together.setDisplayFormat("yyyy-MM-dd")
        self.together.setDate(QDate.fromString(self.cfg["together_date"], "yyyy-MM-dd"))
        names = [self.cfg["her_name"], self.cfg["my_name"]]
        self.cat_rep = QComboBox()
        self.cat_rep.addItems(names)
        self.cat_rep.setCurrentText(self.cfg["pets"]["cat"]["represents"])
        self.dog_rep = QComboBox()
        self.dog_rep.addItems(names)
        self.dog_rep.setCurrentText(self.cfg["pets"]["dog"]["represents"])
        form.addRow("她的昵称", self.her_name)
        form.addRow("你的称呼", self.my_name)
        form.addRow("在一起日期", self.together)
        form.addRow("三花猫代表", self.cat_rep)
        form.addRow("金毛代表", self.dog_rep)
        form.addRow(QLabel("两只小动物分别代表你们俩，点击它们会有不同的反应哦"))
        return w

    # ---------- Tab 2: 纪念日 & 生日 ----------
    def _build_dates(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("纪念日（每年庆祝）"))
        self.ann_table = QTableWidget(0, 4)
        self.ann_table.setHorizontalHeaderLabels(["名称", "月", "日", "祝福语"])
        self.ann_table.horizontalHeader().setStretchLastSection(True)
        for a in self.cfg["anniversaries"]:
            self._add_ann_row(a["name"], a["month"], a["day"], a["message"])
        lay.addWidget(self.ann_table)
        lay.addLayout(self._row_buttons("添加纪念日", self._add_ann_row, self._del_row(self.ann_table)))
        lay.addWidget(QLabel("生日（每年庆祝）"))
        self.birth_table = QTableWidget(0, 4)
        self.birth_table.setHorizontalHeaderLabels(["名字", "月", "日", "农历(1=是)"])
        self.birth_table.horizontalHeader().setStretchLastSection(True)
        for b in self.cfg.get("birthdays", []):
            self._add_birth_row(b["name"], b["month"], b["day"], b.get("lunar", False))
        lay.addWidget(self.birth_table)
        lay.addLayout(self._row_buttons("添加生日", self._add_birth_row, self._del_row(self.birth_table)))
        lay.addWidget(QLabel(f"每月 {self.cfg['monthly_anniversary_day']} 日会自动庆祝月纪念"))
        return w

    def _add_ann_row(self, name="", month=None, day=None, msg=""):
        if month is None:
            month, day, name = 12, 18, ""
        r = self.ann_table.rowCount()
        self.ann_table.insertRow(r)
        for c, v in enumerate([name, str(month), str(day), msg]):
            self.ann_table.setItem(r, c, QTableWidgetItem(str(v)))

    def _add_birth_row(self, name="", month=None, day=None, lunar=False):
        if month is None:
            month, day, name = 1, 1, ""
        r = self.birth_table.rowCount()
        self.birth_table.insertRow(r)
        for c, v in enumerate([name, str(month), str(day), "1" if lunar else ""]):
            self.birth_table.setItem(r, c, QTableWidgetItem(str(v)))

    def _row_buttons(self, add_text, add_fn, del_fn):
        box = QHBoxLayout()
        b_add = QPushButton(add_text)
        b_add.clicked.connect(add_fn)
        b_del = QPushButton("删除选中")
        b_del.clicked.connect(del_fn)
        box.addWidget(b_add)
        box.addWidget(b_del)
        box.addStretch(1)
        return box

    def _del_row(self, table):
        def fn():
            row = table.currentRow()
            if row >= 0:
                table.removeRow(row)
        return fn

    # ---------- Tab 3: 提醒 ----------
    def _build_reminders(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.rem_enabled = QCheckBox("开启暖心提醒")
        self.rem_enabled.setChecked(self.cfg["reminders"]["enabled"])
        lay.addWidget(self.rem_enabled)
        self.rem_table = QTableWidget(0, 2)
        self.rem_table.setHorizontalHeaderLabels(["时间 (HH:MM)", "提醒内容"])
        self.rem_table.horizontalHeader().setStretchLastSection(True)
        for item in self.cfg["reminders"]["items"]:
            self._add_rem_row(item["time"], item["text"])
        lay.addWidget(self.rem_table)
        box = QHBoxLayout()
        b_add = QPushButton("添加提醒")
        b_add.clicked.connect(lambda: self._add_rem_row("12:00", "该休息一下啦 ☕"))
        b_del = QPushButton("删除选中")
        b_del.clicked.connect(self._del_row(self.rem_table))
        b_def = QPushButton("恢复默认")
        b_def.clicked.connect(self._restore_reminders)
        box.addWidget(b_add)
        box.addWidget(b_del)
        box.addWidget(b_def)
        box.addStretch(1)
        lay.addLayout(box)
        return w

    def _add_rem_row(self, time="", text=""):
        r = self.rem_table.rowCount()
        self.rem_table.insertRow(r)
        self.rem_table.setItem(r, 0, QTableWidgetItem(time))
        self.rem_table.setItem(r, 1, QTableWidgetItem(text))

    def _restore_reminders(self):
        self.rem_table.setRowCount(0)
        for item in messages.DEFAULT_REMINDERS:
            self._add_rem_row(item["time"], item["text"])

    # ---------- Tab 4: 情话 ----------
    def _build_notes(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.note_enabled = QCheckBox("开启随机情话")
        self.note_enabled.setChecked(self.cfg["love_notes"]["enabled"])
        lay.addWidget(self.note_enabled)
        interval_box = QHBoxLayout()
        interval_box.addWidget(QLabel("平均间隔（分钟）"))
        self.note_interval = QSpinBox()
        self.note_interval.setRange(10, 720)
        self.note_interval.setValue(self.cfg["love_notes"]["interval_min"])
        interval_box.addWidget(self.note_interval)
        interval_box.addStretch(1)
        lay.addLayout(interval_box)
        self.note_table = QTableWidget(0, 2)
        self.note_table.setHorizontalHeaderLabels(["说话者（三花/金毛/留空=我）", "文案"])
        self.note_table.horizontalHeader().setStretchLastSection(True)
        for note in self.cfg["love_notes"]["notes"]:
            if isinstance(note, dict):
                speaker = {v: k for k, v in SPEAKER_MAP.items()}.get(note.get("speaker"), "")
                self._add_note_row(speaker, note["text"])
            else:
                self._add_note_row("", note)
        lay.addWidget(self.note_table)
        box = QHBoxLayout()
        b_add = QPushButton("添加一句")
        b_add.clicked.connect(lambda: self._add_note_row("", ""))
        b_del = QPushButton("删除选中")
        b_del.clicked.connect(self._del_row(self.note_table))
        b_def = QPushButton("恢复内置情话库")
        b_def.clicked.connect(self._restore_notes)
        box.addWidget(b_add)
        box.addWidget(b_del)
        box.addWidget(b_def)
        box.addStretch(1)
        lay.addLayout(box)
        lay.addWidget(QLabel("留空情话列表 = 使用内置情话库（共 %d 句）" % len(messages.DEFAULT_NOTES)))
        return w

    def _add_note_row(self, speaker="", text=""):
        r = self.note_table.rowCount()
        self.note_table.insertRow(r)
        self.note_table.setItem(r, 0, QTableWidgetItem(speaker))
        self.note_table.setItem(r, 1, QTableWidgetItem(text))

    def _restore_notes(self):
        self.note_table.setRowCount(0)
        for note in messages.DEFAULT_NOTES:
            if isinstance(note, dict):
                speaker = {v: k for k, v in SPEAKER_MAP.items()}.get(note.get("speaker"), "")
                self._add_note_row(speaker, note["text"])
            else:
                self._add_note_row("", note)

    # ---------- 保存 ----------
    def _cell(self, table, r, c):
        item = table.item(r, c)
        return item.text().strip() if item else ""

    def apply_to(self, cfg):
        cfg["her_name"] = self.her_name.text().strip() or "宝贝"
        cfg["my_name"] = self.my_name.text().strip() or "我"
        cfg["together_date"] = self.together.date().toString("yyyy-MM-dd")
        cfg["pets"]["cat"]["represents"] = self.cat_rep.currentText()
        cfg["pets"]["dog"]["represents"] = self.dog_rep.currentText()

        cfg["anniversaries"] = []
        for r in range(self.ann_table.rowCount()):
            name, m, d, msg = (self._cell(self.ann_table, r, c) for c in range(4))
            if m.isdigit() and d.isdigit():
                cfg["anniversaries"].append({
                    "name": name or "纪念日",
                    "month": int(m), "day": int(d),
                    "message": msg or "今天是个特别的日子，想陪你一起度过 💕",
                })

        cfg["birthdays"] = []
        for r in range(self.birth_table.rowCount()):
            name, m, d, lunar = (self._cell(self.birth_table, r, c) for c in range(4))
            if m.isdigit() and d.isdigit():
                cfg["birthdays"].append({
                    "name": name or "她",
                    "month": int(m), "day": int(d),
                    "lunar": lunar.strip() in ("1", "是", "农历", "y", "Y", "yes"),
                })

        cfg["reminders"]["enabled"] = self.rem_enabled.isChecked()
        cfg["reminders"]["items"] = []
        for r in range(self.rem_table.rowCount()):
            t, text = self._cell(self.rem_table, r, 0), self._cell(self.rem_table, r, 1)
            if t:
                cfg["reminders"]["items"].append({"time": t, "text": text})

        cfg["love_notes"]["enabled"] = self.note_enabled.isChecked()
        cfg["love_notes"]["interval_min"] = self.note_interval.value()
        cfg["love_notes"]["notes"] = []
        for r in range(self.note_table.rowCount()):
            speaker, text = self._cell(self.note_table, r, 0), self._cell(self.note_table, r, 1)
            if not text:
                continue
            sp = SPEAKER_MAP.get(speaker, None)
            cfg["love_notes"]["notes"].append({"text": text, "speaker": sp} if sp else text)

        cfgmod.save_config(cfg)
        cfgmod.set_autostart(self.autostart.isChecked())
