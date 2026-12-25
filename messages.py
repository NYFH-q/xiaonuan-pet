# -*- coding: utf-8 -*-
"""内置文案库：问候、提醒、情话、点击反应、纪念日信息。"""
import random
from datetime import date, datetime

from config import days_together, next_occurrence


def format_text(text, cfg):
    n = days_together(cfg)
    return (text.replace("{her}", cfg["her_name"])
            .replace("{my}", cfg["my_name"])
            .replace("{n}", str(n)))


# ---- 按时间段的开机问候 ----
GREETINGS = [
    (5, 9, "早上好呀 {her} ☀️ 新的一天，也要被喜欢的事情填满哦"),
    (9, 11, "上午好 {her} ✨ 今天也是元气满满的一天"),
    (11, 13, "中午好 {her}，记得按时吃午饭哦 🍚"),
    (13, 17, "下午好 {her} ☁️ 累了就伸个懒腰，喝口水吧"),
    (17, 19, "傍晚好 {her} 🌇 今天的夕阳应该很好看"),
    (19, 23, "晚上好 {her} 💤 辛苦啦，今晚也要早点休息"),
    (23, 5, "夜深了 {her} 🌙 还没睡吗？早点休息，明天见"),
]


def greet(cfg):
    hour = datetime.now().hour
    for start, end, text in GREETINGS:
        if start <= hour < end or (start > end and (hour >= start or hour < end)):
            return format_text(text, cfg)
    return "你好呀 {her}".format(her=cfg["her_name"])


# ---- 内置情话库（speaker: cat=三花 / dog=金毛 / None=我的口吻）----
DEFAULT_NOTES = [
    "今天也要记得想我一点点 😊",
    "无论多忙，都要好好吃饭",
    "你认真的样子，一定很好看",
    "累了就休息一下，我一直在",
    "今天的你，也是我心里最亮的那颗星 ✨",
    "看到这条消息，就当你收到我的拥抱啦 🤗",
    "天气变化记得加减衣服哦",
    "你已经很棒了，不用给自己太大压力",
    "要是想我了，就戳戳屏幕上的小可爱",
    "每天开机第一件事：想我；第二件事：看看我在不在 💗",
    "你的笑容，是我最想收藏的风景",
    "不开心的事可以讲给我听，我永远站在你这边",
    "今天过得怎么样？无论好坏，我都想听",
    "给你寄了一份快递：是用心打包的想念 📦",
    "我们要一起去看很多很多次日落",
    "你值得所有温柔和偏爱",
    "慢慢来，我们有的是时间",
    "看到这条消息，记得笑一下 😄",
    "我的备忘录里，全是关于你的小事",
    "你不在的时候，时间过得好慢",
    "答应我，今天也要开开心心的",
    "听说爱笑的人运气不会差，所以你要多笑 😉",
    "今天的烦恼就到此为止吧，明天继续努力",
    "你是我平淡生活里的惊喜",
    {"text": "喵～本喵才不是特意等你开机呢，只是刚好路过", "speaker": "cat"},
    {"text": "今天也要想我哦，不然我就……趴你键盘上", "speaker": "cat"},
    {"text": "勉强承认你摸头的技术还不错", "speaker": "cat"},
    {"text": "喵，该吃饭啦，本喵命令你现在就去！", "speaker": "cat"},
    {"text": "看什么看，没见过这么可爱的猫吗", "speaker": "cat"},
    {"text": "困了就来撸我一下，保管治愈", "speaker": "cat"},
    {"text": "本喵巡视过了，你今天的桌面很干净，奖励一朵小花 🌸", "speaker": "cat"},
    {"text": "别人撸猫我都不让，只给{her}撸，哼", "speaker": "cat"},
    {"text": "汪！你回来啦，我等你好久啦", "speaker": "dog"},
    {"text": "无论发生什么，我都会一直陪着你", "speaker": "dog"},
    {"text": "今天也要一起加油哦，我在旁边给你打气", "speaker": "dog"},
    {"text": "好想快点见到你，然后疯狂摇尾巴", "speaker": "dog"},
    {"text": "你摸摸我的头，烦恼就都飞走啦", "speaker": "dog"},
    {"text": "汪，该休息啦，眼睛要好好保护", "speaker": "dog"},
    {"text": "我最喜欢的事：陪你吃饭、陪你散步、陪你发呆", "speaker": "dog"},
    {"text": "你是全世界最好的主人——划掉——女朋友！", "speaker": "dog"},
]

# ---- 点击反应 ----
CLICK_LINES = {
    "cat": [
        "喵！干嘛戳我",
        "嘿嘿，痒痒的",
        "给你比个小心心 💗",
        "本喵心情很好，允许你再戳一下",
        "再戳我就蹭你屏幕了！",
        "喵～（蹭了蹭你的鼠标）",
    ],
    "dog": [
        "汪！我摇尾巴啦",
        "好喜欢你摸摸我",
        "转个圈给你看 🌀",
        "要抱抱吗？我随时有空",
        "嘿嘿嘿，汪～",
        "汪！今天也最喜欢你啦",
    ],
}


def click_line(cfg, pet_key):
    return random.choice(CLICK_LINES[pet_key])


def love_notes(cfg):
    notes = cfg["love_notes"]["notes"]
    return notes if notes else DEFAULT_NOTES


def monthly_countdown(cfg):
    """距离下一个月纪念（每月 md 日）还有几天。"""
    md = cfg["monthly_anniversary_day"]
    today = date.today()
    try:
        d = today.replace(day=md)
    except ValueError:
        d = today.replace(day=28)
    if d < today:
        if today.month == 12:
            d = d.replace(year=today.year + 1, month=1)
        else:
            d = d.replace(month=today.month + 1)
    return (d - today).days


def anniversary_info(cfg):
    """双击/右键查看的纪念日信息。"""
    n = days_together(cfg)
    her, my = cfg["her_name"], cfg["my_name"]
    md = cfg["monthly_anniversary_day"]
    d1 = monthly_countdown(cfg)
    lines = [f"💕 {her} & {my}", f"在一起第 {n} 天"]
    ann = cfg["anniversaries"][0] if cfg["anniversaries"] else None
    if ann:
        d2 = (next_occurrence(ann["month"], ann["day"]) - date.today()).days
        lines.append(f"下次月纪念还有 {d1} 天（每月{md}日）")
        lines.append(f"下次纪念日还有 {d2} 天（{ann['month']}月{ann['day']}日）")
    return "\n".join(lines)
