"""精选公开的 Codex 人工重置数据。所有结果均为第三方资料，网络访问由调用方负责。"""
from __future__ import annotations

import json
import re
from datetime import datetime
from html.parser import HTMLParser


EXTRA_SOURCES = (
    ("codex_reset_today", "https://codexreset.today/reset-status.json"),
    ("codex_observatory", "https://codex.gussuriworks.com/api/current?locale=zh"),
    ("codex_x_archive", "https://codexreset.live/tibo/x"),
    ("reset_alerts_telegram", "https://t.me/s/ResetAlerts"),
)


def _time(value) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", value
    ):
        return ""
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return value


def _post(value) -> str:
    # Telegram 的 /i/status/ 只标明帖子 ID，不能据此推断作者。
    if not isinstance(value, str):
        return ""
    match = re.fullmatch(r"https://(?:www\.)?(?:twitter|x)\.com/((?:thsottiaux|i)/status/[0-9]{1,20})/?(?:[?#]\S*)?", value)
    return "https://x.com/" + match[1] if match else ""


def _plain(value) -> str:
    if not isinstance(value, str) or re.search(r"<(?:script|style|iframe|template)\b", value, re.I):
        return ""
    value = re.sub(r"https?://\S+|<[^<>]*>", " ", value)
    return " ".join(value.split())[:800]


def _reset_message(text: str) -> bool:
    if re.search(
        r"\b(?:password|settings|(?:daily|weekly|5[- ]hour) (?:usage |limit |quota )*resets?|"
        r"every (?:5 hours|week|day)|(?:used?|redeem(?:ed)?) (?:my|your) (?:banked )?reset)\b|密码|自然重置",
        text, re.I,
    ):
        return False
    return bool(re.search(r"\breset(?:s|ting)?\b|重置", text, re.I) and re.search(
        r"\b(?:codex|openai|automatic|banked|global|quota|usage|limits?|credits?|everyone|tomorrow|today|"
        r"next week|tonight|soon|again|resets? (?:by|at|before)|land(?:s|ed|ing)?|available|confirmed|"
        r"done|coming|activated)\b|额度|赠卡", text, re.I
    ))


def _today(data: dict) -> list[str]:
    generated = _time(data.get("generated_at"))
    tracks = data.get("tracks")
    if (data.get("source") != "Codex Reset Radar (codexreset.today)" or data.get("unofficial") is not True
            or not generated or not isinstance(tracks, dict)):
        return []
    lines = []
    forecast = tracks.get("forecast")
    if (isinstance(forecast, dict) and forecast.get("state") == "estimated"
            and forecast.get("reason") == "official_history_only"):
        point = _time(forecast.get("next_reset_at"))
        generated_at = datetime.fromisoformat(generated.replace("Z", "+00:00"))
        if point and datetime.fromisoformat(point.replace("Z", "+00:00")) > generated_at:
            lines.append(f"Codex Reset Radar 第三方历史估算，预计下次重置 {point}（生成于 {generated}）")
    for key, label in (("latest_signal", "公开信号"), ("latest_official_announcement", "公告转述，非到账证明")):
        item = data.get(key)
        if not isinstance(item, dict):
            continue
        when, title = _time(item.get("published_at")), _plain(item.get("title"))
        if not when or not _reset_message(title):
            continue
        source = item.get("source_url") or item.get("source")
        link = _post(source.rpartition(" ")[2]) if isinstance(source, str) else ""
        if link:
            lines.append(f"{link} {when} Codex 第三方{label} {title}")
        elif key == "latest_signal" and title.startswith("[Community, unconfirmed]"):
            lines.append(f"{when} Codex 社区报告，未经核实 {title}")
    return lines


def _observatory(data: dict) -> list[str]:
    checked, health, view = _time(data.get("checkedAt")), data.get("dataHealth"), data.get("viewModel")
    if (data.get("schemaVersion") != "public-v1" or not checked or not isinstance(view, dict)
            or not isinstance(health, dict) or health.get("stale") is not False or health.get("overall") != "ok"):
        return []
    lines = []
    # 站点提供的是各时限内的累计概率，不能相加或当作已经执行的置信度。
    probabilities = []
    for hours in (12, 24, 48, 72):
        p = view.get(f"probability{hours}h")
        if type(p) in (float, int) and 0 <= p <= 1:
            probabilities.append(f"{hours}h 内 {p:.2%}")
    if probabilities:
        lines.append(f"Codex 第三方重置概率预测，基准时间 {checked}，未来" + "，".join(probabilities))
    window = view.get("activeWindow")
    if isinstance(window, dict) and window.get("active") is True and window.get("kind") == "official":
        link, opened = _post(window.get("source")), _time(window.get("openedAt"))
        if link and opened:
            label = "赠送重置卡" if window.get("noticeKind") == "banked" else "额度重置"
            parts = [link, opened, f"Codex 第三方转述{label}预告", _plain(window.get("summary"))]
            if window.get("isOverduePending"):
                parts.append("已过期，执行待核实")
            else:
                start = _time(window.get("expectedAt"))
                end = _time(window.get("expectedEndAt"))
                if start and not window.get("isDeadlineStartEstimated"):
                    parts.append("预计 " + start)
                if end:
                    parts.append(("截止 " if window.get("isDeadlineStartEstimated") else "窗口结束 ") + end)
            lines.append(" ".join(parts))
    history = view.get("recentHistory")
    for item in history[:12] if isinstance(history, list) else []:
        if not isinstance(item, dict) or item.get("recordKind") not in ("confirmed_global", "banked_distribution"):
            continue
        link, when = _post(item.get("source")), _time(item.get("resetAt"))
        if link and when:
            kind = "赠送重置卡" if item["recordKind"] == "banked_distribution" else "人工额度重置"
            announced = _time(item.get("signalAt"))
            signal = f"预告 {announced} " if announced else ""
            lines.append(f"{link} Codex 第三方历史 {signal}{kind}时间约 {when} {_plain(item.get('title'))}")
    return lines


class _Posts(HTMLParser):
    """逐条绑定正文、时间及出处，避免让相邻帖子共用日期或引用。"""

    _HIDDEN = {"script", "style", "noscript", "template", "svg"}

    def __init__(self, telegram: bool):
        super().__init__()
        self.telegram = telegram
        self.tag = "div" if telegram else "article"
        self.depth = 0
        self.hidden = 0
        self.posts: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        if tag in self._HIDDEN:
            self.hidden += 1
        if self.hidden:
            return
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if not self.depth:
            post = attrs.get("data-post") or ""
            if self.telegram:
                if tag != "div" or not re.fullmatch(r"ResetAlerts/[0-9]+", post):
                    return
            elif tag != "article" or "tibo-post" not in classes:
                return
            self.url = "https://t.me/" + post if self.telegram else ""
            self.when = self.link = ""
            self.body: list[str] = []
            self.reading = False
            self.body_depth = 0
        if tag == self.tag:
            self.depth += 1
        if tag == "time":
            self.when = _time(attrs.get("datetime"))
        elif tag == "a" and (self.reading if self.telegram else "tibo-source" in classes):
            self.link = _post(attrs.get("href")) or self.link
        elif (self.telegram and "tgme_widget_message_text" in classes) or (not self.telegram and tag == "p"):
            self.reading = True
            self.body_depth = self.depth
        elif tag == "br" and self.reading:
            self.body.append(" ")

    def handle_data(self, data):
        if self.depth and self.reading and not self.hidden:
            self.body.append(data)

    def handle_endtag(self, tag):
        if tag in self._HIDDEN:
            self.hidden = max(0, self.hidden - 1)
            return
        if self.hidden or not self.depth:
            return
        if tag == ("div" if self.telegram else "p") and self.depth == self.body_depth:
            self.reading = False
        if tag == self.tag:
            self.depth -= 1
            if not self.depth:
                self._finish()

    def _finish(self):
        message = _plain("".join(self.body))
        if not self.when or not _reset_message(message):
            return
        if self.telegram:
            label = "Codex Telegram 社区转述，未经核实"
        elif self.link.startswith("https://x.com/thsottiaux/status/"):
            label = "Codex X 第三方存档"
        else:
            return
        self.posts[self.url or self.link] = f"{self.link} {self.when} {label} {message} {self.url}".strip()


def extract_feed(source_id: str, text: str) -> str:
    """从指定公开响应中取证。未知格式、空页面及解析失败不产生任何信号。"""
    if not isinstance(text, str) or not text or len(text) > 2 * 1024 * 1024:
        return ""
    try:
        if source_id in ("codex_reset_today", "codex_observatory"):
            data = json.loads(text.lstrip("\ufeff"))
            if not isinstance(data, dict) or data.get("error"):
                return ""
            lines = _today(data) if source_id == "codex_reset_today" else _observatory(data)
        elif source_id in ("codex_x_archive", "reset_alerts_telegram"):
            if re.search(r"<title[^>]*>\s*(?:sign in|log in|login|just a moment|access denied|登录|请登录)", text, re.I):
                return ""
            parser = _Posts(source_id == "reset_alerts_telegram")
            parser.feed(text)
            parser.close()
            # 公开存档按新到旧排列，Telegram 则从旧到新。
            lines = list(parser.posts.values())
            if parser.telegram:
                lines.reverse()
        else:
            return ""
        return "\n".join(lines[:8])
    except (ValueError, RecursionError, AssertionError):
        return ""
