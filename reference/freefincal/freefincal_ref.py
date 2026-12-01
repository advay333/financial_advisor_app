"""Reference re-implementation of the Freefincal Robo-Advisory Tool v7.0 calculations.

Source: created using the free robo advisory template available at freefincal.com
(Freefincal Robo-Advisory Tool v7.0, Oct 2024, by M. Pattabiraman).

PURPOSE: a test oracle, NOT the application's engine.
- It reproduces the workbook *as it is*, including its quirks (for example, current goal
  holdings growing over the investing years instead of the years to the goal, and the
  18% "GST" on annuity premiums). Our engine may deliberately differ; when it does, compare
  against this module and document the difference.
- It is plain Python 3 with no dependencies and is not a technology-stack choice.
- Only the calculations that were verified against the workbook's own cached values are
  included. The tests in test_freefincal_ref.py cite the exact workbook cell for every
  expected number. Parameters marked UNTESTED exist so the function signature matches the
  workbook, but the sample workbook never exercises them.

Not included (no sample data to verify against): recurring goals (Step 4B), the unified
portfolio (Step 6B), the DIY bucket calculator, post-retirement income streams, and goal
investments that continue into retirement.

The model, cell references and conventions are documented in
docs/Freefincal_Knowledge_Base.md (sections in brackets below refer to it).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

# --------------------------------------------------------------------------------------
# Conventions  [section 3]
# --------------------------------------------------------------------------------------


def excel_round(x: float, digits: int = 0) -> float:
    """Excel ROUND: halves round away from zero (8.5 -> 9). Python's round() would give 8.

    Returns an int when digits == 0.
    """
    m = 10 ** digits
    r = math.floor(abs(x) * m + 0.5 + 1e-9) / m
    r = r if x >= 0 else -r
    return int(r) if digits == 0 else r


def solve_increasing(f: Callable[[float], float], target: float,
                     lo: float = 0.0, hi: float = 1e10, iterations: int = 200) -> float:
    """Find x with f(x) == target for an increasing f (stands in for Excel Goal Seek)."""
    for _ in range(iterations):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def years_in_retirement(age: int, retirement_age: int, life_expectancy: int = 90,
                        spouse_age: Optional[int] = None) -> int:
    """Settings!C10. `age` is the older spouse's age (Step 1!D7); `spouse_age` the younger
    spouse's age (Step 1!F8), or None if not married. Horizon runs until the younger spouse
    reaches `life_expectancy`."""
    gap = (age - spouse_age) if (spouse_age is not None and spouse_age < age) else 0
    return life_expectancy - max(age, retirement_age) + gap


# --------------------------------------------------------------------------------------
# Retirement corpus: bucket method  [section 7] and income flooring [section 12.1]
# --------------------------------------------------------------------------------------


def bucket_tenures(years_in_ret: int, income_bucket_years: int = 15) -> List[int]:
    """Settings!E13:E16: tenures of the income, low-, medium- and high-risk buckets."""
    t0 = min(income_bucket_years, years_in_ret)
    if excel_round(0.4 * years_in_ret) < 15:
        t1 = excel_round(0.5 * (years_in_ret - t0))
        t2 = excel_round(0.25 * (years_in_ret - t0))
    else:
        t1 = excel_round(0.25 * years_in_ret)
        t2 = excel_round(0.20 * years_in_ret)
    return [t0, t1, t2, years_in_ret - t0 - t1 - t2]


def bucket_equity_shares(years_in_ret: int) -> List[float]:
    """Settings!C19:C22: equity share of the income, low-, medium- and high-risk buckets."""
    t = years_in_ret
    return [0.0,
            0.2 if t <= 25 else 0.4 if t <= 35 else 0.5,
            0.3 if t <= 25 else 0.5 if t <= 35 else 0.7,
            0.7 if t <= 25 else 1.0]


def bucket_growth_rates(years_in_ret: int, years_to_retirement: int,
                        equity_return: float = 0.10, fi_return: float = 0.075,
                        reduce_returns: bool = True) -> List[Optional[float]]:
    """Settings!C14:C16: growth rate of buckets 1-3 until they start paying (index 0 is None).

    reduce_returns=True is Settings!K18 = "Y" (the sample). False is UNTESTED.
    """
    haircut = 0.0
    if reduce_returns:
        haircut = 0.02 if years_to_retirement >= 20 else 0.01 if years_to_retirement >= 10 else 0.0
    eq, fi = equity_return - haircut, fi_return - haircut
    return [None] + [excel_round(s * eq + (1 - s) * fi, 2) for s in bucket_equity_shares(years_in_ret)[1:]]


@dataclass
class RetirementCorpus:
    first_year_expense: float           # low stress buckets!F6
    tenures: List[int]                  # Settings!E13:E16
    growth_rates: List[Optional[float]]  # Settings!C14:C16
    corpus_at_bucket_start: List[float]  # M5, R5, W5, AB5
    investment_at_retirement: List[float]  # M6, R6, W6, AB6 (= G16:G19)
    bucket_total: float                 # G25
    emergency: float                    # F13
    annuity_corpus: float               # income flooring!F12 (0 for plain buckets)
    gross_corpus: float                 # F9  -> Step 3!B12
    net_corpus: float                   # Step 3!B11
    post_retirement_equity: float       # D41 -> Step 3!B21


def retirement_corpus(monthly_expense: float, annual_expense: float,
                      years_to_retirement: int, years_in_ret: int,
                      inflation_pre: float = 0.07, inflation_post: float = 0.06,
                      equity_return: float = 0.10, fi_return: float = 0.075,
                      ladder_return: float = 0.05, reduce_returns: bool = True,
                      floor_fraction: Optional[float] = None, annuity_rate: float = 0.04,
                      fv_current_investments: float = 0.0,   # UNTESTED: Step 2!C14:C18
                      maturities_after_retirement: float = 0.0,  # UNTESTED: Step 2!D44
                      ) -> RetirementCorpus:
    """Retirement corpus by the bucket method ('low stress buckets' sheet).

    With floor_fraction set (Step 3!B8 = Yes, B9 = fraction), this is the 'income flooring'
    sheet: a level annuity of floor_fraction x first-year need is bought at annuity_rate and
    subtracted from every year's need.

    Not modelled: post-retirement income streams and goal SIPs continuing into retirement.
    """
    e1 = (12 * monthly_expense + annual_expense) * (1 + inflation_pre) ** years_to_retirement
    floor = e1 * floor_fraction if floor_fraction else 0.0
    tenures = bucket_tenures(years_in_ret)
    growth = bucket_growth_rates(years_in_ret, years_to_retirement, equity_return, fi_return, reduce_returns)
    shares = bucket_equity_shares(years_in_ret)

    at_start, invest = [], []
    start = 0
    for b, n in enumerate(tenures):
        c = sum(max(0.0, e1 * (1 + inflation_post) ** (start + j) - floor) / (1 + ladder_return) ** j
                for j in range(n))
        at_start.append(c)
        invest.append(c if b == 0 else c / (1 + growth[b]) ** start)
        start += n

    total = sum(invest)
    emergency = 0.05 * max(fv_current_investments, total)
    annuity_corpus = floor / annuity_rate if floor_fraction else 0.0
    gross = total + emergency + annuity_corpus - maturities_after_retirement
    net = max(0.0, gross - fv_current_investments)
    equity_share = sum(i * s for i, s in zip(invest, shares)) / total if total else 0.0
    return RetirementCorpus(e1, tenures, growth, at_start, invest, total, emergency,
                            annuity_corpus, gross, net, equity_share)


# --------------------------------------------------------------------------------------
# Glide paths  [sections 8.1 and 9]
# --------------------------------------------------------------------------------------


def _three_segment_path(years: int, start_eq: float, end_eq: float,
                        s1: int, s2: int, s3: int) -> List[float]:
    mid = (start_eq + end_eq) / 2
    d2 = (start_eq - mid) / (s2 or 1)
    d3 = (mid - end_eq) / (s3 or 1)
    path, eq = [], start_eq
    for y in range(1, years + 1):
        if start_eq == end_eq or y <= s1:
            eq = start_eq
        elif y <= s1 + s2:
            eq -= d2
        else:
            eq -= d3
        path.append(eq)
    return path


def retirement_glide_path(years_to_retirement: int, retirement_age: int,
                          post_retirement_equity: float) -> List[float]:
    """Settings!C25:G28 -> Step 3!H2:H51 (default robo schedule, Step 3!B146 = No).

    UNTESTED against the workbook: the sample file uses a custom schedule (B146 = Yes).
    """
    t = years_to_retirement
    end_eq = 0.2 if retirement_age >= 60 else post_retirement_equity
    start_eq = 0.6 if t >= 10 else end_eq
    s1 = excel_round(0.5 * t) if t > 20 else excel_round(0.4 * t)
    s2 = excel_round(0.3 * t)
    return _three_segment_path(t, start_eq, end_eq, s1, s2, t - s1 - s2)


def goal_glide_path(investing_years: int, flexible: bool = False) -> List[float]:
    """Settings!C44:G48 (and the matching blocks for goals 2-6) -> Step 4A column F."""
    t = investing_years
    if flexible:  # UNTESTED
        start_eq = 0.1 if t <= 5 else 0.2 if t <= 7 else 0.4 if t <= 10 else 0.6 if t <= 15 else 0.7
        end_eq = 0.1 if t <= 5 else 0.2
    else:
        start_eq = 0.0 if t <= 5 else 0.1 if t <= 7 else 0.3 if t <= 10 else 0.5 if t <= 15 else 0.6
        end_eq = 0.0
    s1 = excel_round(0.5 * t) if t > 20 else max(1, excel_round(0.4 * t))
    s2 = max(1, excel_round(0.3 * t))
    s3 = max(0, t - s1 - s2)
    return _three_segment_path(t, start_eq, end_eq, s1, s2, s3)


# --------------------------------------------------------------------------------------
# Accumulation: annual step, contributions at the START of each year  [section 3]
# --------------------------------------------------------------------------------------


def sip_corpus(first_monthly_sip: float, step_up: float, equity_path: Sequence[float],
               equity_return: float, fi_return: float) -> float:
    """Corpus_y = (Corpus_{y-1} + 12 x SIP_y) x (1 + r_y)."""
    corpus = 0.0
    for y, eq in enumerate(equity_path):
        r = eq * equity_return + (1 - eq) * fi_return
        corpus = (corpus + 12 * first_monthly_sip * (1 + step_up) ** y) * (1 + r)
    return corpus


def lump_sum_corpus(amount: float, equity_path: Sequence[float],
                    equity_return: float, fi_return: float) -> float:
    corpus = amount
    for eq in equity_path:
        corpus *= 1 + eq * equity_return + (1 - eq) * fi_return
    return corpus


def required_retirement_sip(net_corpus: float, step_up: float, equity_path: Sequence[float],
                            equity_return: float = 0.10, fi_return: float = 0.075) -> float:
    """Step 3!M2: what the 'Retirement' macro finds with Goal Seek."""
    return solve_increasing(lambda s: sip_corpus(s, step_up, equity_path, equity_return, fi_return),
                            net_corpus)


# --------------------------------------------------------------------------------------
# One-time goals (Step 4A)  [section 9]
# --------------------------------------------------------------------------------------


@dataclass
class OneTimeGoal:
    future_cost: float                 # B9
    fv_current_holdings: float         # B19
    net_corpus: float                  # B18
    equity_path: List[float] = field(default_factory=list)  # F column
    monthly_sip: float = 0.0           # I3 (Goal Seek)
    lump_sum: float = 0.0              # M3 (Goal Seek), invested when investing starts


def one_time_goal(cost_today: float, years_to_goal: int, years_to_start: int,
                  inflation: float = 0.10,
                  equity_now: float = 0.0, taxable_fi_now: float = 0.0, taxfree_fi_now: float = 0.0,
                  lump_sum_expected: float = 0.0,   # UNTESTED: B16
                  step_up: float = 0.0,              # UNTESTED: B17
                  flexible: bool = False,            # UNTESTED: B3
                  equity_return: float = 0.10, fi_return: float = 0.06, taxfree_return: float = 0.07,
                  equity_path: Optional[Sequence[float]] = None) -> OneTimeGoal:
    """Step 4A, one goal block. Reproduces the workbook exactly, including quirk #1:
    current holdings grow for (years_to_goal - years_to_start) years, not years_to_goal."""
    future_cost = cost_today * (1 + inflation) ** years_to_goal
    n = years_to_goal - years_to_start                       # quirk #1 (workbook behaviour)
    fv_hold = (equity_now * (1 + equity_return) ** n
               + taxable_fi_now * (1 + fi_return) ** n
               + taxfree_fi_now * (1 + taxfree_return) ** n)
    net = max(0.0, future_cost - lump_sum_expected - fv_hold) if future_cost >= 0 else 0.0
    if years_to_start >= years_to_goal:   # the macro sets both answers to 0
        return OneTimeGoal(future_cost, fv_hold, net)
    path = list(equity_path) if equity_path is not None else goal_glide_path(n, flexible)
    sip = solve_increasing(lambda s: sip_corpus(s, step_up, path, equity_return, fi_return), net)
    lump = solve_increasing(lambda m: lump_sum_corpus(m, path, equity_return, fi_return), net)
    return OneTimeGoal(future_cost, fv_hold, net, path, sip, lump)


# --------------------------------------------------------------------------------------
# Annuity laddering  [section 12.3]
# --------------------------------------------------------------------------------------


def effective_tax_rate_old_regime(annual_income: float) -> float:
    """annuity laddering!C10 (old-regime slabs with 4% cess, as hard-coded in the workbook)."""
    e = annual_income
    if e > 1_000_000:
        return ((112_500 + (e - 1_000_000) * 0.30) * 1.04) / e
    if e > 500_000:
        return ((12_500 + (e - 500_000) * 0.20) * 1.04) / e
    return 0.0


@dataclass
class AnnuityPurchase:
    purchase_age: int
    annual_annuity: float          # G15:G20
    post_tax_rate: float           # F15:F20
    premium: float                 # I15:I20 (includes the workbook's 18% "GST")
    funds_needed_today: float      # L15:L20


def annuity_ladder(yearly_expenses: Sequence[float], retirement_age: int,
                   quoted_rates: Sequence[float], waiting_returns: Sequence[Optional[float]],
                   rate_decline: float = 0.01, gst: float = 0.18, max_age: int = 90,
                   emergency_fraction: float = 0.05):
    """Buy an annuity at retirement and every 10 years after (stand-alone sheet).

    yearly_expenses: expense need for each retirement year, as read from low stress buckets
    columns L/Q/V/AA (net of post-retirement income; equal to the gross expense when there
    is none, as in the sample).
    Returns (purchases, total_today, total_with_emergency) = (rows 15-20, C22, F22).
    """
    tax = effective_tax_rate_old_regime(yearly_expenses[0])
    n = len(yearly_expenses)
    covered = [0.0] * n
    purchases: List[AnnuityPurchase] = []
    for k in range(6):
        age = retirement_age + 10 * k
        lo = 10 * k
        if age > max_age or lo >= n:
            break
        need = max(yearly_expenses[j] - covered[j] for j in range(lo, min(lo + 10, n)))
        rate = quoted_rates[k] * (1 - rate_decline) ** (10 * k)
        post = rate * (1 - tax)
        premium = need / post * (1 + gst)
        today = premium if k == 0 else premium / (1 + waiting_returns[k]) ** (10 * k)
        purchases.append(AnnuityPurchase(age, need, post, premium, today))
        for j in range(lo, n):
            covered[j] += need
    total = sum(p.funds_needed_today for p in purchases)
    return purchases, total, total * (1 + emergency_fraction)
