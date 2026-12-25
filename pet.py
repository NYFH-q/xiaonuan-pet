# -*- coding: utf-8 -*-
"""桌面宠物主窗口：三花猫 + 金毛形象贴图，姿态变换、气泡消息、拖拽。"""
import json
import math
import os
import random
import time
from datetime import datetime

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import config as cfgmod
import messages

INK = QColor("#6B5147")   # 气泡文字
PINK = QColor("#F2A9C0")

POSE_ORDER = ["idle", "happy", "sad", "sleep", "wink"]


def _ms():
    return int(time.monotonic() * 1000)


def ui_font(size=10):
    """选择系统里可用的中文字体（Windows / macOS 通用）。"""
    families = QFontDatabase.families()
    for fam in ("Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC"):
        if fam in families:
            return QFont(fam, size)
    return QFont(size)


def heart_path(x, y, s):
    """以 (x, y) 为中心、半宽 s 的爱心路径。"""
    path = QPainterPath()
    path.moveTo(x, y + 0.7 * s)
    path.cubicTo(x - 1.1 * s, y + 0.1 * s, x - 0.75 * s, y - 0.85 * s, x, y - 0.35 * s)
    path.cubicTo(x + 0.75 * s, y - 0.85 * s, x + 1.1 * s, y + 0.1 * s, x, y + 0.7 * s)
    return path


class SpriteSet:
    """一只动物的全部姿态贴图。solid bbox 用于把实心底边对齐到地面。"""

    def __init__(self, kind):
        self.poses = {}
        d = cfgmod.resource_dir()
        with open(os.path.join(d, "manifest.json"), "r", encoding="utf-8") as f:
            manifest = json.load(f)
        key = "calico_cat" if kind == "cat" else "golden_retriever"
        for pose in POSE_ORDER:
            name = key if pose == "idle" else f"{key}_{pose}"
            m = manifest[name]
            img = QImage(os.path.join(d, name + ".png"))
            self.poses[pose] = {"img": img, "w": m["w"], "h": m["h"], "solid": m["solid"]}


class PetWindow(QWidget):
    W, H = 360, 300
    CAT_X, DOG_X = 102, 258
    BASE_Y = 292
    PET_H = 180          # 站立姿态实心高度
    PET_H_SLEEP = 135    # 睡觉姿态实心高度

    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        flags |= Qt.WindowDoesNotAcceptFocus
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(cfgmod.APP_NAME)
        self.setFixedSize(self.W, self.H)
        self.debug_bg = False

        self.sets = {"cat": SpriteSet("cat"), "dog": SpriteSet("dog")}

        # 姿态状态
        self.t0 = _ms()
        self.happy_until = {"cat": 0, "dog": 0}
        self.wink_until = {"cat": 0, "dog": 0}
        self.next_wink = {"cat": _ms() + 2500, "dog": _ms() + 4200}
        self.sad_until = {"cat": 0, "dog": 0}
        self.wake_until = {"cat": 0, "dog": 0}
        self.particles = []          # {"x","y","vy","age","life","size"}
        # 气泡
        self.bubble_text = None
        self.bubble_until = 0
        self.bubble_queue = []
        # 拖动
        self._press = None
        self._moved = False
        self._last_click = 0
        # 定时器
        self.anim = QTimer(self)
        self.anim.timeout.connect(self._tick)
        self.anim.start(33)
        self.couple_timer = QTimer(self)
        self.couple_timer.timeout.connect(self._couple_heart)
        self._schedule_couple_heart()
        self.sad_timer = QTimer(self)
        self.sad_timer.timeout.connect(self._sad_moment)
        self._schedule_sad_moment()
        self.sched = None  # main 里注入
        self._place_initial()

    # ---------- 位置 ----------
    def _place_initial(self):
        pos = self.cfg.get("position")
        if pos:
            self.move(int(pos[0]), int(pos[1]))
        else:
            geo = QApplication.primaryScreen().availableGeometry()
            self.move(geo.right() - self.W - 16, geo.bottom() - self.H - 16)
        self._clamp_to_screens()

    def _clamp_to_screens(self):
        screens = QApplication.screens()
        if not screens:
            return
        x, y = self.x(), self.y()
        for scr in screens:
            g = scr.availableGeometry()
            if x < g.right() - 60 and x + self.W > g.left() + 60 and y < g.bottom() - 40 and y + self.H > g.top() + 40:
                return
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.right() - self.W - 16, g.bottom() - self.H - 16)

    # ---------- 姿态判定 ----------
    @staticmethod
    def _night():
        h = datetime.now().hour
        return h >= 23 or h < 7

    def _pose_for(self, key, now):
        if self._night():
            if now < self.wake_until[key]:
                return "happy"
            return "sleep"
        if now < self.happy_until[key]:
            return "happy"
        if now < self.sad_until[key]:
            return "sad"
        if now < self.wink_until[key]:
            return "wink"
        return "idle"

    # ---------- 消息 ----------
    def show_bubble(self, text, ms=None):
        if ms is None:
            ms = max(4000, 260 * len(text))
        if self.bubble_text is None:
            self.bubble_text = text
            self.bubble_until = _ms() + ms
        else:
            if len(self.bubble_queue) < 4:
                self.bubble_queue.append((text, ms))

    def celebrate(self):
        """撒爱心：特别日庆祝。"""
        for _ in range(14):
            self.particles.append({
                "x": random.randint(40, self.W - 40),
                "y": random.randint(30, 140),
                "vy": -random.uniform(0.5, 1.2),
                "age": 0,
                "life": random.randint(1800, 2600),
                "size": random.uniform(7, 13),
            })

    def spawn_hearts(self, x, y, n=6):
        for _ in range(n):
            self.particles.append({
                "x": x + random.uniform(-10, 10),
                "y": y + random.uniform(-4, 4),
                "vy": -random.uniform(0.9, 1.5),
                "age": 0,
                "life": random.randint(1100, 1800),
                "size": random.uniform(6, 11),
            })

    # ---------- 调度 ----------
    def start(self):
        QTimer.singleShot(600, lambda: self.show_bubble(messages.greet(self.cfg)))

    def _tick(self):
        now = _ms()
        # 眨眼（wink 姿态）调度
        if not self._night():
            for k in ("cat", "dog"):
                if now >= self.next_wink[k]:
                    self.wink_until[k] = now + 380
                    self.next_wink[k] = now + random.randint(3200, 7500)
        # 气泡切换
        if self.bubble_text is not None and now >= self.bubble_until:
            if self.bubble_queue:
                self.bubble_text, dur = self.bubble_queue.pop(0)
                self.bubble_until = now + dur
            else:
                self.bubble_text = None
        # 粒子
        for pt in self.particles:
            pt["age"] += 33
            pt["y"] += pt["vy"]
            pt["x"] += math.sin(pt["age"] / 180.0) * 0.8
        self.particles = [p for p in self.particles if p["age"] < p["life"]]
        self.update()

    def _schedule_couple_heart(self):
        self.couple_timer.start(random.randint(20000, 45000))

    def _couple_heart(self):
        if not self._night():
            self.spawn_hearts((self.CAT_X + self.DOG_X) / 2, self.BASE_Y - 100, n=1)
        self._schedule_couple_heart()

    def _schedule_sad_moment(self):
        self.sad_timer.start(random.randint(50, 110) * 60 * 1000)

    def _sad_moment(self):
        """偶尔的小情绪：随机一只小动物想你了。"""
        now = _ms()
        if not self._night() and random.random() < 0.5:
            key = random.choice(("cat", "dog"))
            self.sad_until[key] = now + 6000
            pet_name = self.cfg["pets"][key]["name"]
            line = "喵…（有点想你了）" if key == "cat" else "汪…（有点想你了）"
            self.show_bubble(f"{pet_name}：{line}")
        self._schedule_sad_moment()

    def _happy_demo(self):
        now = _ms()
        self.happy_until = {"cat": now + 1500, "dog": now + 1500}
        self.spawn_hearts(self.CAT_X, self.BASE_Y - 130, 5)
        self.spawn_hearts(self.DOG_X, self.BASE_Y - 130, 5)

    # ---------- 绘制 ----------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.debug_bg:
            p.fillRect(self.rect(), QColor("#FDF0F5"))
        t = (_ms() - self.t0) / 1000.0
        now = _ms()
        for key, cx in (("cat", self.CAT_X), ("dog", self.DOG_X)):
            self._draw_pet(p, key, cx, t, now)
        for pt in self.particles:
            self._draw_particle(p, pt)
        self._draw_bubble(p, now)

    def _draw_pet(self, p, key, cx, t, now):
        pose = self._pose_for(key, now)
        spr = self.sets[key].poses[pose]
        solid = spr["solid"]
        sh = solid[3] - solid[1]
        target_h = self.PET_H_SLEEP if pose == "sleep" else self.PET_H
        s = target_h / sh
        w, h = spr["w"] * s, spr["h"] * s
        scx = (solid[0] + solid[2]) / 2.0
        phase = 0.0 if key == "cat" else 2.4
        happy = now < self.happy_until[key]
        hp = 1.0 - (self.happy_until[key] - now) / 1500.0 if happy else 0.0

        # 动作变换：呼吸起伏 / 开心蹦跳 / 微微摇晃
        if pose == "sleep":
            bob = math.sin(t * 1.2 + phase) * 1.5
            jump, tilt = 0.0, 0.0
        elif happy:
            bob = 0.0
            jump = math.sin(min(hp * 1.3, 1.0) * math.pi) * 20
            tilt = math.sin(t * 9.0 + phase) * 2.5
        elif pose == "sad":
            bob, jump, tilt = 0.0, 0.0, -1.5
        else:
            bob = math.sin(t * 2.0 + phase) * 2.5
            jump, tilt = 0.0, math.sin(t * 2.2 + phase) * 0.8

        ground = self.BASE_Y
        # 地面阴影
        p.setPen(Qt.NoPen)
        shadow_w = (solid[2] - solid[0]) * s * 0.34
        if pose == "sleep":
            p.setBrush(QColor(74, 59, 50, 22))
            p.drawEllipse(QPointF(cx, ground - 2), shadow_w, 4)
        else:
            p.setBrush(QColor(74, 59, 50, 26))
            p.drawEllipse(QPointF(cx, ground - 2), shadow_w, 5)

        # 贴图：实心底边对齐地面，绕底边中心做动作
        p.save()
        p.translate(cx, ground - bob - jump)
        p.rotate(tilt)
        p.drawImage(QRectF(-scx * s, -solid[3] * s, w, h), spr["img"])
        p.restore()

    def _draw_particle(self, p, pt):
        k = pt["age"] / pt["life"]
        alpha = 1.0 - k
        s = pt["size"] * (1.0 - 0.25 * k)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(240, 110, 140, int(230 * alpha)))
        p.drawPath(heart_path(pt["x"], pt["y"], s))

    def _draw_bubble(self, p, now):
        if not self.bubble_text:
            return
        remain = self.bubble_until - now
        fade = min(1.0, remain / 300.0) if remain < 300 else 1.0
        font = ui_font(10)
        p.setFont(font)
        fm = QFontMetrics(font)
        pad = 12
        maxw = self.W - 40
        th = fm.boundingRect(QRect(0, 0, maxw, 400), int(Qt.TextWordWrap | Qt.AlignLeft), self.bubble_text).height()
        rect = QRectF(10, 8, maxw + pad * 2, th + pad * 2)
        p.setPen(QPen(QColor(242, 169, 192, int(255 * fade)), 2))
        p.setBrush(QColor(255, 255, 255, int(245 * fade)))
        p.drawRoundedRect(rect, 14, 14)
        cx = self.W / 2.0
        p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygonF([QPointF(cx - 9, rect.bottom() - 1), QPointF(cx + 9, rect.bottom() - 1), QPointF(cx, rect.bottom() + 10)]))
        p.setPen(QColor(107, 81, 71, int(255 * fade)))
        p.drawText(rect.adjusted(pad, pad, -pad, -pad), int(Qt.TextWordWrap | Qt.AlignLeft), self.bubble_text)

    # ---------- 交互 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = e.globalPos() - self.frameGeometry().topLeft()
            self._moved = False

    def mouseMoveEvent(self, e):
        if self._press is not None and e.buttons() & Qt.LeftButton:
            delta = e.globalPos() - self.frameGeometry().topLeft() - self._press
            if not self._moved and delta.manhattanLength() > 6:
                self._moved = True
            if self._moved:
                self.move(e.globalPos() - self._press)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._press is not None:
            was_drag = self._moved
            self._press = None
            self._moved = False
            if was_drag:
                self._clamp_to_screens()
                self.cfg["position"] = [self.x(), self.y()]
                cfgmod.save_config(self.cfg)
            else:
                now = _ms()
                if now - self._last_click < 350:
                    self._last_click = 0
                    self._show_anniversary_info()
                else:
                    self._last_click = now
                    self._react(e.pos())

    def _react(self, pos):
        d_cat = (pos.x() - self.CAT_X) ** 2 + (pos.y() - (self.BASE_Y - 90)) ** 2
        d_dog = (pos.x() - self.DOG_X) ** 2 + (pos.y() - (self.BASE_Y - 90)) ** 2
        key = "cat" if d_cat <= d_dog else "dog"
        now = _ms()
        cx = self.CAT_X if key == "cat" else self.DOG_X
        pet_name = self.cfg["pets"][key]["name"]

        if self._night() and now >= self.wake_until[key]:
            # 睡觉被戳醒
            self.wake_until[key] = now + 1600
            self.happy_until[key] = now + 1600
            self.spawn_hearts(cx, self.BASE_Y - 130, 4)
            line = "喵…干嘛啦，人家在睡觉 zzz" if key == "cat" else "汪…zzz 咦？你还没睡呀"
            self.show_bubble(f"{pet_name}：{line}")
            return
        if now < self.sad_until[key]:
            # 哄好了
            self.sad_until[key] = 0
            self.happy_until[key] = now + 1500
            self.spawn_hearts(cx, self.BASE_Y - 130, 6)
            self.show_bubble(f"{pet_name}：你一理我，我就好啦 💕")
            return
        self.happy_until[key] = now + 1500
        self.spawn_hearts(cx, self.BASE_Y - 130)
        self.show_bubble(f"{pet_name}：{messages.click_line(self.cfg, key)}")

    def _show_anniversary_info(self):
        self.show_bubble(messages.anniversary_info(self.cfg), ms=9000)
        self.celebrate()
        now = _ms()
        self.happy_until = {"cat": now + 1500, "dog": now + 1500}

    def _open_settings(self):
        from settings import SettingsDialog
        dlg = SettingsDialog(self.cfg, self)
        if dlg.exec():
            dlg.apply_to(self.cfg)
            if self.sched:
                self.sched.reload(self.cfg)

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        a1 = menu.addAction("💕 看看我们的纪念日")
        a2 = menu.addAction("📝 设置")
        menu.addSeparator()
        a3 = menu.addAction("🔔 暖心提醒")
        a3.setCheckable(True)
        a3.setChecked(bool(self.cfg["reminders"]["enabled"]))
        a4 = menu.addAction("💌 随机来一句情话")
        a5 = menu.addAction("🚀 开机自启")
        a5.setCheckable(True)
        a5.setChecked(cfgmod.is_autostart())
        menu.addSeparator()
        a6 = menu.addAction("退出")
        act = menu.exec(e.globalPos())
        if act == a1:
            self._show_anniversary_info()
        elif act == a2:
            self._open_settings()
        elif act == a3:
            self.cfg["reminders"]["enabled"] = act.isChecked()
            cfgmod.save_config(self.cfg)
            if self.sched:
                self.sched.reload(self.cfg)
        elif act == a4:
            if self.sched:
                self.sched.trigger_love_note()
        elif act == a5:
            cfgmod.set_autostart(act.isChecked())
        elif act == a6:
            QApplication.instance().quit()
