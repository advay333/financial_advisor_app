"""Checks freefincal_ref.py against values cached in the workbook itself.

Every expected number below is the value Excel saved in
`Freefincal-Robo-advisory-tool-Oct 18th 2024.xlsm`, cited as 'Sheet'!Cell.

Sample inputs saved in the workbook:
  Step 1:   age 30 (D7), married (F7), spouse 28 (F8)
  Step 2:   monthly expenses 50,000 (B3), annual expenses 50,000 (B4), retire at 60 (B6),
            SIP step-up 10% (B9), no current investments, no post-retirement income
  Step 3:   custom equity schedule ON (B146 = Yes, C154:C183), income flooring OFF (B8),
            floor fraction 100% (B9, still used by the 'income flooring' sheet)
  Settings: default assumptions
  Step 4A:  goals 2, 3, 4, 6 = Rs 25 lakh today, needed in 20 yrs, investing starts in 5 yrs,
            10% inflation, Rs 50,000 each in equity / taxable FI / tax-free FI, no step-up.
            (Goals 1 and 5 hold stale Goal Seek results and are deliberately not used.)

Run from this folder:  python -m unittest -v
"""

import unittest

import freefincal_ref as ff

AGE, SPOUSE, RETIRE = 30, 28, 60
YTR = RETIRE - AGE
T = ff.years_in_retirement(AGE, RETIRE, 90, SPOUSE)

# Step 3!C154:C183: the custom equity schedule saved in the sample file
CUSTOM_RETIREMENT_PATH = [0.2, 0.3, 0.4, 0.5, 0.6] + [0.7] * 13 + [
    0.67, 0.65, 0.62, 0.59, 0.56, 0.53, 0.5, 0.47, 0.44, 0.41, 0.38, 0.35]


class Conventions(unittest.TestCase):
    def test_excel_round_halves_away_from_zero(self):
        self.assertEqual(ff.excel_round(8.5), 9)       # Python's round(8.5) == 8
        self.assertEqual(ff.excel_round(4.25), 4)
        self.assertEqual(ff.excel_round(0.065, 2), 0.07)

    def test_years_in_retirement(self):
        self.assertEqual(T, 32)                        # Settings!C10


class RetirementBuckets(unittest.TestCase):
    def setUp(self):
        self.r = ff.retirement_corpus(50_000, 50_000, YTR, T)

    def test_tenures_and_growth(self):
        self.assertEqual(self.r.tenures, [15, 9, 4, 4])           # Settings!E13:E16
        self.assertEqual(self.r.growth_rates[1:], [0.07, 0.07, 0.08])  # Settings!C14:C16

    def test_first_year_expense(self):
        self.assertAlmostEqual(self.r.first_year_expense, 4947965.7777303196, places=4)  # LSB!F6

    def test_bucket_corpus(self):
        expected_start = [79377612.749593288, 110880071.84278829,   # LSB!M5, R5
                          81288045.469890669, 102624284.52916937]   # LSB!W5, AB5
        expected_now = [79377612.749593288, 40188040.697077498,     # LSB!M6, R6
                        16025663.406633014, 11895562.652523778]     # LSB!W6, AB6
        for got, exp in zip(self.r.corpus_at_bucket_start, expected_start):
            self.assertAlmostEqual(got, exp, places=2)
        for got, exp in zip(self.r.investment_at_retirement, expected_now):
            self.assertAlmostEqual(got, exp, places=2)
        self.assertAlmostEqual(self.r.bucket_total, 147486879.50582758, places=2)  # LSB!G25
        self.assertAlmostEqual(self.r.emergency, 7374343.9752913788, places=2)     # LSB!F13

    def test_gross_and_net_corpus(self):
        self.assertAlmostEqual(self.r.gross_corpus, 154861223.48111895, places=2)  # LSB!F9
        self.assertAlmostEqual(self.r.net_corpus, 154861223.48111895, places=2)    # Step 3!B11

    def test_post_retirement_equity(self):
        self.assertAlmostEqual(self.r.post_retirement_equity, 0.24397838475692668, places=10)  # LSB!D41


class IncomeFlooring(unittest.TestCase):
    def test_flooring_corpus(self):
        r = ff.retirement_corpus(50_000, 50_000, YTR, T, floor_fraction=1.0, annuity_rate=0.04)
        self.assertAlmostEqual(r.annuity_corpus, 123699144.44325799, places=2)  # 'income flooring'!F12
        self.assertAlmostEqual(r.bucket_total, 74409116.176798835, places=2)    # 'income flooring'!G25
        self.assertAlmostEqual(r.emergency, 3720455.8088399419, places=2)       # 'income flooring'!F13
        self.assertAlmostEqual(r.gross_corpus, 201828716.42889678, places=2)    # 'income flooring'!F9


class RetirementSip(unittest.TestCase):
    def test_sip_with_custom_schedule(self):
        net = ff.retirement_corpus(50_000, 50_000, YTR, T).net_corpus
        sip = ff.required_retirement_sip(net, 0.10, CUSTOM_RETIREMENT_PATH)
        self.assertAlmostEqual(sip, 28674.503423243284, places=4)   # Step 3!M2


class OneTimeGoals(unittest.TestCase):
    def setUp(self):
        self.g = ff.one_time_goal(2_500_000, 20, 5, inflation=0.10,
                                  equity_now=50_000, taxable_fi_now=50_000, taxfree_fi_now=50_000)

    def test_costs(self):
        self.assertAlmostEqual(self.g.future_cost, 16818749.873314023, places=3)        # Step 4A!B62
        self.assertAlmostEqual(self.g.fv_current_holdings, 466641.89516153414, places=4)  # Step 4A!B72
        self.assertAlmostEqual(self.g.net_corpus, 16352107.978152489, places=3)         # Step 4A!B71

    def test_glide_path(self):
        expected = [0.5] * 6 + [0.45, 0.4, 0.35, 0.3, 0.25, 0.1875, 0.125, 0.0625, 0.0]  # Step 4A!F56:F70
        for got, exp in zip(self.g.equity_path, expected):
            self.assertAlmostEqual(got, exp, places=10)
        self.assertEqual(len(self.g.equity_path), 15)

    def test_sip_and_lump_sum(self):
        self.assertAlmostEqual(self.g.monthly_sip, 50273.89105254467, places=4)  # Step 4A!I56
        self.assertAlmostEqual(self.g.lump_sum, 5632031.0607325826, places=2)    # Step 4A!M56


class AnnuityLadder(unittest.TestCase):
    def test_ladder(self):
        e1 = ff.retirement_corpus(50_000, 50_000, YTR, T).first_year_expense
        expenses = [e1 * 1.06 ** j for j in range(T)]
        purchases, total, with_emergency = ff.annuity_ladder(
            expenses, RETIRE,
            quoted_rates=[0.07, 0.076, 0.095, 0.11, 0.09, 0.10],            # 'annuity laddering'!D15:D20
            waiting_returns=[None, 0.05, 0.08, 0.07, 0.07, 0.06])          # 'annuity laddering'!K16:K20
        self.assertAlmostEqual(ff.effective_tax_rate_old_regime(expenses[0]),
                               0.27258986485362302, places=12)              # 'annuity laddering'!C10
        self.assertEqual([p.purchase_age for p in purchases], [60, 70, 80, 90])  # B15:B18
        annual = [8359484.0713407705, 6611078.7221065322, 11839435.101147963, 3313715.7397719808]  # G15:G18
        today = [193724297.19341862, 95789180.786719531, 53031148.613705978, 8678727.5816867203]   # L15:L18
        for p, a, t in zip(purchases, annual, today):
            self.assertAlmostEqual(p.annual_annuity, a, places=2)
            self.assertAlmostEqual(p.funds_needed_today, t, places=1)
        self.assertAlmostEqual(total, 351223354.17553091, places=1)            # C22
        self.assertAlmostEqual(with_emergency, 368784521.88430744, places=1)   # F22


if __name__ == "__main__":
    unittest.main()
