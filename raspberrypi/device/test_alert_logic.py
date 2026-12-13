"""alert_logic 단위 시험:  python3 -m unittest test_alert_logic -v"""

import unittest

from alert_logic import AlertLogic


class Recorder:
    def __init__(self):
        self.msgs = []

    def __call__(self, cnt, con):
        self.msgs.append((cnt, con))

    def last(self, cnt):
        for c, con in reversed(self.msgs):
            if c == cnt:
                return con
        return None


class AlertLogicTest(unittest.TestCase):
    def setUp(self):
        self.rec = Recorder()
        self.logic = AlertLogic(self.rec)
        self.logic.start(now=0)

    def test_start_publishes_none(self):
        self.assertEqual(self.rec.last("alert")["state"], "none")
        self.assertEqual(self.rec.last("stats")["unacked"], 0)

    def test_important_needs_two_of_three(self):
        self.assertEqual(self.logic.update_sound([("Doorbell", 0.6)], now=1), [])
        self.assertEqual(self.logic.update_sound([("Speech", 0.9)], now=2), [])
        self.assertEqual(self.logic.update_sound([("Ding-dong", 0.55)], now=3), ["doorbell"])
        a = self.rec.last("alert")
        self.assertEqual((a["state"], a["sound"], a["room"], a["level"]),
                         ("active", "doorbell", "entrance", "important"))

    def test_single_strong_hit_fires(self):
        # 노크처럼 짧은 소리: 한 번이라도 0.7 이상이면 바로 알림 (실제 녹음에서 0.74 로 한 번만 잡힌 경우)
        self.assertEqual(self.logic.update_sound([("Knock", 0.74)], now=1), ["knock"])

    def test_single_medium_hit_waits(self):
        self.assertEqual(self.logic.update_sound([("Knock", 0.59)], now=1), [])
        self.assertEqual(self.logic.update_sound([("Silence", 0.8)], now=2), [])
        self.assertEqual(self.logic.update_sound([("Silence", 0.8)], now=3), [])

    def test_emergency_fires_once(self):
        self.assertEqual(self.logic.update_sound([("Fire alarm", 0.45)], now=1), ["fire_alarm"])
        self.assertEqual(self.rec.last("alert")["room"], "all")

    def test_sustained_alarm_fires_fire_alarm(self):
        # 벨이 계속 울리는 화재경보 실기기 녹음: Alarm 이 0.26~0.8 로 이어짐 (Smoke detector 는 안 나옴)
        seq = [0.50, 0.33, 0.33, 0.26]
        for t, s in enumerate(seq[:-1], start=1):
            self.assertNotIn("fire_alarm",
                             self.logic.update_sound([("Telephone", 0.6), ("Alarm", s)], now=t))
        fired = self.logic.update_sound([("Telephone", 0.6), ("Alarm", seq[-1])], now=4)
        self.assertIn("fire_alarm", fired)
        a = self.rec.last("alert")
        self.assertEqual((a["sound"], a["level"], a["room"]), ("fire_alarm", "emergency", "all"))

    def test_brief_alarm_between_doorbells_ignored(self):
        # 초인종 녹음: 딩동 사이에 Alarm 0.33, 0.50 이 한 번씩 섞여 나옴 -> 화재경보가 아니어야 함
        seq = [("Doorbell", 0.92), ("Alarm", 0.33), ("Doorbell", 0.94), ("Doorbell", 0.80),
               ("Alarm", 0.50), ("Doorbell", 0.97), ("Doorbell", 0.98)]
        fired = []
        for t, c in enumerate(seq, start=1):
            fired += self.logic.update_sound([c], now=t)
        self.assertNotIn("fire_alarm", fired)
        self.assertIn("doorbell", fired)

    def test_low_score_ignored(self):
        for t in range(5):
            self.assertEqual(self.logic.update_sound([("Doorbell", 0.3)], now=t), [])

    def test_cooldown(self):
        self.logic.update_sound([("Fire alarm", 0.9)], now=1)
        self.assertEqual(self.logic.update_sound([("Fire alarm", 0.9)], now=5), [])
        self.assertEqual(self.logic.update_sound([("Fire alarm", 0.9)], now=12), ["fire_alarm"])
        self.assertEqual(self.rec.last("stats")["counts"]["fire_alarm"], 2)

    def test_lower_level_does_not_replace_higher(self):
        self.logic.update_sound([("Fire alarm", 0.9)], now=1)
        self.logic.update_sound([("Doorbell", 0.9)], now=2)
        self.logic.update_sound([("Doorbell", 0.9)], now=3)
        self.assertEqual(self.rec.last("alert")["sound"], "fire_alarm")
        self.assertEqual(self.rec.last("stats")["unacked"], 2)
        self.assertEqual(self.rec.last("sound")["sound"], "doorbell")

    def test_thumb_up_hold_acks(self):
        self.logic.update_sound([("Fire alarm", 0.9)], now=1)
        self.assertFalse(self.logic.update_gesture("Thumb_Up", now=2.0))
        self.assertFalse(self.logic.update_gesture("Thumb_Up", now=2.5))
        self.assertTrue(self.logic.update_gesture("Thumb_Up", now=3.1))
        a = self.rec.last("alert")
        self.assertEqual(a["state"], "acked")
        self.assertIsNotNone(a["acked_time"])
        self.assertEqual(self.rec.last("stats")["unacked"], 0)

    def test_thumb_interrupted_does_not_ack(self):
        self.logic.update_sound([("Fire alarm", 0.9)], now=1)
        self.logic.update_gesture("Thumb_Up", now=2.0)
        self.logic.update_gesture("Open_Palm", now=2.5)
        self.assertFalse(self.logic.update_gesture("Thumb_Up", now=2.9))
        self.assertEqual(self.logic.active["state"], "active")

    def test_counts_continue_from_saved(self):
        rec = Recorder()
        logic = AlertLogic(rec, counts={"knock": 4, "unknown_key": 9})
        logic.start(now=0)
        self.assertEqual(rec.last("stats")["counts"]["knock"], 4)
        self.assertNotIn("unknown_key", rec.last("stats")["counts"])
        logic.update_sound([("Knock", 0.9)], now=1)
        self.assertEqual(rec.last("stats")["counts"]["knock"], 5)

    def test_escalation_only_for_emergency(self):
        self.logic.update_sound([("Fire alarm", 0.9)], now=0)
        self.assertFalse(self.logic.tick(now=20))
        self.assertTrue(self.logic.tick(now=31))
        self.assertTrue(self.logic.tick(now=62))
        self.assertFalse(self.logic.tick(now=200))  # 최대 3단계
        self.assertEqual(self.rec.last("alert")["stage"], 3)

        logic2 = AlertLogic(Recorder())
        logic2.update_sound([("Knock", 0.9)], now=0)
        logic2.update_sound([("Knock", 0.9)], now=1)
        self.assertFalse(logic2.tick(now=100))


if __name__ == "__main__":
    unittest.main()
