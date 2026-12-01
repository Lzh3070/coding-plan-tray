import unittest

from main import Provider, parse_minimax_payload


class MiniMaxParserTests(unittest.TestCase):
    def test_shared_quota_uses_explicit_percent_including_zero(self):
        payload = {
            "base_resp": {"status_code": 0},
            "model_remains": [
                {"model_name": "video", "current_interval_remaining_percent": 100},
                {
                    "model_name": "general",
                    "current_interval_remaining_percent": 100,
                    "end_time": 1796108400000,
                    "current_weekly_remaining_percent": 0,
                    "current_weekly_total_count": 100,
                    "current_weekly_usage_count": 100,
                    "weekly_end_time": 1796572800000,
                },
            ],
        }

        windows = parse_minimax_payload(payload)

        self.assertEqual([w.label for w in windows], ["5小时额度", "周额度"])
        self.assertEqual([w.remaining_pct for w in windows], [100.0, 0.0])
        self.assertEqual([w.reset_epoch for w in windows], [1796108400.0, 1796572800.0])
        self.assertTrue(all(w.is_percentage for w in windows))
        self.assertTrue(Provider("MiniMax", True, windows=windows).is_exhausted)

    def test_legacy_count_represents_remaining_quota(self):
        payload = {
            "base_resp": {"status_code": 0},
            "model_remains": [{
                "model_name": "MiniMax-M*",
                "current_interval_total_count": 1500,
                "current_interval_usage_count": 1200,
                "current_weekly_status": 3,
                "current_weekly_remaining_percent": 100,
            }],
        }

        window, = parse_minimax_payload(payload)

        self.assertEqual((window.used, window.remaining, window.remaining_pct), (300, 1200, 80))
        self.assertFalse(window.is_percentage)

    def test_video_quota_alone_does_not_create_a_coding_plan_card(self):
        payload = {
            "base_resp": {"status_code": 0},
            "model_remains": [{"model_name": "video", "current_interval_remaining_percent": 90}],
        }

        self.assertEqual(parse_minimax_payload(payload), [])

    def test_upstream_business_error_is_rejected(self):
        payload = {"base_resp": {"status_code": 1004}}

        with self.assertRaisesRegex(ValueError, "1004"):
            parse_minimax_payload(payload)
