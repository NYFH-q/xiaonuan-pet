# -*- coding: utf-8 -*-
"""小暖 · 桌面陪伴宠物 入口。用法：python main.py [--smoke]"""
import os
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

import config
import messages
from pet import PetWindow
from reminders import Scheduler


def _clean_qt_env():
    """Qt 在无效的插件路径环境变量下无法启动，防御性清理。"""
    qpp = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", None)
    if qpp is not None and not os.path.isdir(qpp):
        os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)


def main():
    _clean_qt_env()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    cfg = config.load_config()
    pet = PetWindow(cfg)
    pet.sched = Scheduler(cfg, pet)
    pet.show()

    if "--smoke" in sys.argv:
        pet.debug_bg = True
        pet._happy_demo()
        pet.show_bubble(messages.anniversary_info(cfg))
        QTimer.singleShot(1800, lambda: _snap_and_quit(pet, app))
    else:
        pet.start()

    sys.exit(app.exec())


def _snap_and_quit(pet, app):
    out = os.path.join(config.exe_dir(), "preview.png")
    pet.grab().save(out)
    app.quit()


if __name__ == "__main__":
    main()
