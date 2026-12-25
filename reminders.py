# -*- coding: utf-8 -*-
"""提醒与情话调度：定时提醒、随机情话、特别日检测。"""
import random
from datetime import date, datetime

from PySide6.QtCore import QObject, QTimer

import messages


def _birthday_today(b, today):
    """判断生日是否在今天；lunar=True 的按农历换算。"""
    if b.get("lunar"):
        try:
            from zhdate import ZhDate
            lunar_today = ZhDate.from_datetime(datetime.combine(today, datetime.min.time()))
            return (lunar_today.lunar_month, lunar_today.lunar_day) == (b["month"], b["day"])
        except Exception:
            return False
    return (b["month"], b["day"]) == (today.month, today.day)


class Scheduler(QObject):
    def __init__(self, cfg, pet):
        super().__init__()
        self.cfg = cfg
        self.pet = pet
        self.last_date = None
        self.fired = set()
        self.love_timer = QTimer(self)
        self.love_timer.setSingleShot(True)
        self.love_timer.timeout.connect(self._fire_love_note)
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.tick_timer.start(15000)
        self._arm_love_timer(initial=True)
        self._check_special_day()

    def reload(self, cfg):
        self.cfg = cfg
        self.fired.clear()
        self._arm_love_timer(initial=True)

    def _tick(self):
        now = datetime.now()
        if self.last_date != now.date():
            self.last_date = now.date()
            self.fired.clear()
            self._check_special_day()
        if not self.cfg["reminders"]["enabled"]:
            return
        hm = now.strftime("%H:%M")
        for item in self.cfg["reminders"]["items"]:
            if item["time"] == hm and hm not in self.fired:
                self.fired.add(hm)
                self.pet.show_bubble(messages.format_text(item["text"], self.cfg))

    def _arm_love_timer(self, initial=False):
        if not self.cfg["love_notes"]["enabled"]:
            return
        base = self.cfg["love_notes"]["interval_min"] * 60 * 1000
        if initial:
            delay = int(base * random.uniform(0.35, 0.7))
        else:
            delay = int(base * random.uniform(0.75, 1.35))
        self.love_timer.start(max(delay, 5000))

    def _fire_love_note(self):
        notes = messages.love_notes(self.cfg)
        if notes:
            note = random.choice(notes)
            text, speaker = note if isinstance(note, dict) else (note, None)
            prefix = ""
            if speaker == "cat":
                prefix = self.cfg["pets"]["cat"]["name"] + "："
            elif speaker == "dog":
                prefix = self.cfg["pets"]["dog"]["name"] + "："
            self.pet.show_bubble(prefix + messages.format_text(text, self.cfg))
        self._arm_love_timer()

    def trigger_love_note(self):
        self._fire_love_note()

    def _check_special_day(self):
        today = date.today()
        # 生日（支持农历：每年自动换算成当年的公历日期）
        for b in self.cfg.get("birthdays", []):
            if _birthday_today(b, today):
                if b.get("lunar"):
                    text = f"今天是农历{b['month']}月{b['day']}日，{b['name']}的生日！生日快乐 🎂 新的一岁也要平安喜乐，被爱包围 💐"
                else:
                    text = f"今天是{b['name']}的生日！生日快乐 🎂 新的一岁也要平安喜乐，被爱包围 💐"
                self.pet.show_bubble(text, ms=10000)
                self.pet.celebrate()
                return
        # 年度纪念日
        for a in self.cfg["anniversaries"]:
            if (a["month"], a["day"]) == (today.month, today.day):
                self.pet.celebrate()
                self.pet.show_bubble(messages.format_text(a["message"], self.cfg), ms=10000)
                return
        # 月纪念
        if today.day == self.cfg["monthly_anniversary_day"]:
            n = messages.format_text("{n}", self.cfg)
            self.pet.show_bubble(f"今天是我们的月纪念日 💐 在一起第{n}天啦")
            self.pet.celebrate()
