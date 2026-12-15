"""离线样例仅保留四个公开响应中用于判断的字段。"""
import json
import unittest
from urllib.parse import urlsplit

from codex_workbench.reset_feeds import EXTRA_SOURCES, extract_feed


STAMP = "2026-12-11T21:00:18.000Z"
DEADLINE = "2026-12-12T04:00:00+00:00"
POST = "https://x.com/thsottiaux/status/12345"


def today(**fields):
    data = {"source": "Codex Reset Radar (codexreset.today)", "generated_at": STAMP,
            "unofficial": True, "tracks": {}}
    return extract_feed("codex_reset_today", json.dumps({**data, **fields}))


def observatory(view, stale=False):
    data = {"schemaVersion": "public-v1", "checkedAt": STAMP, "viewModel": view,
            "dataHealth": {"stale": stale, "overall": "ok"}}
    return extract_feed("codex_observatory", json.dumps(data))


def article(message, when=STAMP, link=POST):
    return (f'<article class="tibo-post"><div><time datetime="{when}">21:00 UTC</time></div>'
            f'<p>{message}</p><a href="{link}" class="tibo-source">View original on X</a></article>')


def telegram(number, body, when=STAMP):
    return (f'<div data-post="ResetAlerts/{number}"><div class="tgme_widget_message_text js-message_text">'
            f'{body}</div><div>views</div><a><time datetime="{when}">21:00</time></a></div>')


class ResetFeedTests(unittest.TestCase):
    def test_sources_are_unique_extra_public_https_endpoints(self):
        self.assertIsInstance(EXTRA_SOURCES, tuple)
        self.assertEqual(len(dict(EXTRA_SOURCES)), len(EXTRA_SOURCES))
        self.assertEqual({urlsplit(url).hostname for _, url in EXTRA_SOURCES},
                         {"codexreset.today", "codex.gussuriworks.com", "codexreset.live", "t.me"})
        for entry in EXTRA_SOURCES:
            self.assertIsInstance(entry, tuple)
            self.assertEqual(urlsplit(entry[1]).scheme, "https")

    def test_empty_error_login_and_unrecognized_responses_have_no_signal(self):
        for source, _ in EXTRA_SOURCES:
            for text in ("", None, "{", "[]", '{"error":"quota reset"}', "<html>Codex reset</html>",
                         "<title>Log in</title>" + article("Global reset today"),
                         "<template>" + article("Reset landed") + "</template>", "[" * 2000,
                         "x" * (2 * 1024 * 1024 + 1)):
                with self.subTest(source=source, prefix=str(text)[:12]):
                    self.assertEqual(extract_feed(source, text), "")
        self.assertEqual(extract_feed("not_registered", article("Global reset today")), "")

    def test_history_forecast_is_distinct_from_a_reported_post(self):
        forecast = {"state": "estimated", "reason": "official_history_only", "next_reset_at": DEADLINE}
        signal = {"published_at": STAMP, "title": "Tibo on X: Reset lands by 8pm PST. https://t.co/abc",
                  "source": "Tibo @thsottiaux direct X source: " + POST}
        result = today(tracks={"forecast": forecast}, latest_signal=signal).splitlines()
        self.assertIn("第三方历史估算", result[0])
        self.assertIn(DEADLINE, result[0])
        self.assertNotIn(POST, result[0])
        self.assertIn(POST + " " + STAMP, result[1])
        self.assertIn("8pm PST", result[1])
        self.assertNotIn("t.co/", result[1])
        for change in ({"state": "overdue"}, {"next_reset_at": STAMP}, {"next_reset_at": "2026-02-31T00:00:00Z"},
                       {"next_reset_at": "2026-12-13T00:00:00"}, {"reason": "weekly"}):
            self.assertEqual(today(tracks={"forecast": {**forecast, **change}}), "")

    def test_community_and_banked_notices_are_not_completion_proof(self):
        signal = {"published_at": STAMP, "title": "[Community, unconfirmed] Codex reset"}
        banked = {"published_at": STAMP, "title": "Banked reset activated", "source_url": POST}
        result = today(latest_signal=signal, latest_official_announcement=banked)
        self.assertIn("未经核实", result)
        self.assertIn("非到账证明", result)
        self.assertIn(POST, result)
        self.assertEqual(today(source="Other", latest_signal=signal), "")

    def test_probabilities_use_fractional_units_and_skip_regular_resets(self):
        view = {"probability12h": 0, "probability24h": 0.125, "probability48h": 0.4, "probability72h": 1,
                "regularResetForecast": {"expectedAt": DEADLINE},
                "activeWindow": {"active": True, "kind": "regular", "openedAt": STAMP,
                                 "expectedAt": DEADLINE, "source": POST},
                "recentHistory": [{"recordKind": "regular_completed", "resetAt": DEADLINE, "source": POST}]}
        result = observatory(view)
        for item in (STAMP, "12h 内 0.00%", "24h 内 12.50%", "48h 内 40.00%", "72h 内 100.00%"):
            self.assertIn(item, result)
        self.assertNotIn(DEADLINE, result)
        self.assertNotIn(POST, result)
        self.assertEqual(observatory(view, stale=True), "")
        for invalid in (True, -0.1, 25, "0.25", None, float("nan")):
            self.assertEqual(observatory({"probability24h": invalid}), "")

    def test_active_window_does_not_manufacture_a_deadline_start(self):
        window = {"active": True, "kind": "official", "noticeKind": "banked", "source": POST,
                  "openedAt": STAMP, "expectedAt": "2026-12-11T22:00:00Z", "isDeadlineStartEstimated": True,
                  "expectedEndAt": DEADLINE}
        result = observatory({"activeWindow": window})
        self.assertIn(POST, result)
        self.assertIn("赠送重置卡", result)
        self.assertIn("截止 " + DEADLINE, result)
        self.assertNotIn(window["expectedAt"], result)
        self.assertNotIn(DEADLINE, observatory({"activeWindow": dict(window, isOverduePending=True)}))

    def test_history_keeps_distinct_signal_and_execution_times(self):
        event = {"recordKind": "confirmed_global", "signalAt": STAMP, "resetAt": DEADLINE, "source": POST}
        result = observatory({"recentHistory": [None, event, dict(event, recordKind="reference")]})
        self.assertEqual(result.count(POST), 1)
        self.assertIn("预告 " + STAMP, result)
        self.assertIn("人工额度重置时间约 " + DEADLINE, result)

    def test_archive_preserves_reply_clock_and_ignores_noise_and_spoofed_links(self):
        msg = "Global reset tomorrow<br>around 4pm PST. &amp; more"
        page = (article("Reset password today") + article("Codex weekly reset") + article("Skydive") +
                article("Reset landed", when="") + article("Reset landed", link=POST + ".example.org") +
                article("<script>Global reset tomorrow</script>") + article(msg, link=POST + "?s=20") + article(msg))
        result = extract_feed("codex_x_archive", page)
        self.assertEqual(len(result.splitlines()), 1)
        self.assertIn(POST + " " + STAMP, result)
        self.assertIn("Global reset tomorrow around 4pm PST. & more", result)
        self.assertNotIn("<", result)
        self.assertNotIn("s=20", result)

    def test_telegram_preserves_unconfirmed_reports_without_borrowing_a_link(self):
        link = "https://x.com/i/status/12345"
        page = (telegram(21, f'Codex automatic reset announced.<br>Source: <a href="{link}">Tibo on X</a>') +
                telegram(22, "GPT usage increase") + telegram(23, "Automatic reset detected. No official reset announcement.", DEADLINE))
        latest, older = extract_feed("reset_alerts_telegram", page).splitlines()
        self.assertIn(DEADLINE, latest)
        self.assertIn("未经核实", latest)
        self.assertIn("https://t.me/ResetAlerts/23", latest)
        self.assertNotIn("x.com", latest)
        self.assertIn(link + " " + STAMP, older)
        self.assertNotIn("views", older)
        self.assertNotIn(POST, older)

    def test_short_deadline_reply_survives_but_rolling_limits_and_account_actions_do_not(self):
        text = article("Reset by 8pm PST.")
        result = extract_feed("codex_x_archive", text)
        self.assertIn("Reset by 8pm PST.", result)
        self.assertIn(POST, result)
        for message in ("Codex usage resets every 5 hours", "Weekly usage reset in Codex",
                        "I used my banked reset", "Redeem your banked reset", "How to reset your password"):
            self.assertEqual(extract_feed("codex_x_archive", article(message)), "")


if __name__ == "__main__":
    unittest.main()
