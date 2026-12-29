import bot, unittest
H = bot.H
def flat(n): return [(i*H, 99.0, 101.0, 100.0, 100.0) for i in range(n)]
class T(unittest.TestCase):
    def run_(self, after):
        b = flat(210) + [(210*H, 100, 103, 100, 102.0)]
        b += [((211+i)*H, *x) for i, x in enumerate(after)]
        return bot.simulate("X", b, 205*H, 500.0)
    def test_no_signal(self):
        tr, pos, v, *_ = bot.simulate("X", flat(230), 205*H, 500.0)
        self.assertEqual((tr, pos, v), ([], None, 500.0))
    def test_fills_next_open_and_target(self):
        tr, *_ = self.run_([(101, 103, 102, 102), (102, 110, 103, 108)])
        self.assertAlmostEqual(tr[0]["buy"], 102*(1+bot.SLIP)); self.assertEqual(tr[0]["why"], "target")
        want = 500/(1+bot.FEE)*(1+bot.TARGET)*(1-bot.SLIP)*(1-bot.FEE)-500
        self.assertAlmostEqual(tr[0]["pnl"], want)
    def test_stop_wins_tie(self):
        tr, *_ = self.run_([(90, 120, 102, 102)]); self.assertEqual(tr[0]["why"], "stop")
    def test_gap_through_stop_fills_at_open(self):
        tr, *_ = self.run_([(101, 103, 102, 102), (80, 91, 90, 85)])
        self.assertAlmostEqual(tr[0]["sell"], 90*(1-bot.SLIP))
    def test_time_limit(self):
        tr, *_ = self.run_([(101, 103, 102, 102)]*30)
        self.assertEqual(tr[0]["why"], "24h limit"); self.assertEqual(tr[0]["closed"]-tr[0]["opened"], 24*H)
unittest.main()
