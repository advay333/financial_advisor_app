# Freefincal Robo-Advisory Tool v7.0: Knowledge Base

> **Source:** created using the free robo advisory template available at freefincal.com (Freefincal Robo-Advisory Tool v7.0, Oct 2024, by M. Pattabiraman). File: `Freefincal-Robo-advisory-tool-Oct 18th 2024.xlsm`.
>
> **What this is:** a plain-English description of every calculation in the workbook, written so the maths can be rebuilt without opening Excel. It is the reference the BRD (`Financial_Planning_BRD_v0.1.docx`, Appendix B) points to.
>
> **Companion file:** [Freefincal_Formula_Reference.md](Freefincal_Formula_Reference.md) lists all **17,633 formula cells (825 distinct patterns)** verbatim, plus every input cell, dropdown, conditional format, chart range, named range and the full VBA source. Use this file to understand the model and that file to check a specific cell.
>
> **Licence note:** the workbook's Read Me requires that anything derived from it for commercial use carries the source line above. It also says the author bears no responsibility for advice derived from it (SEBI rules put that on the adviser). Treat it as a calculation reference only (BRD section 9).

**Verification legend** used in the section headings:

- ✅ **Verified:** re-implemented independently in Python from the formulas below. It reproduces the workbook's cached values exactly (to the rupee) **for the one input set saved in the file** ([section 14](#14-worked-example-the-sample-file-reproduced)). The re-implementation and its tests are in [reference/freefincal/](../reference/freefincal/README.md).
- 📖 **Read from formulas:** documented from the formulas, but the sample file has no data that exercises it, so there's nothing to check against.

**Branches the sample file does not exercise** (read from formulas only, even inside ✅ sections):

- **Retirement:** post-retirement income streams, current retirement holdings (`Step 2!B14:B18`), policy maturities (`D44`), goals still being funded after retirement, already retired, under 10 years to retirement, retiring before 60, `Settings!K18` = N.
- **One-time goals:** flexible goals, SIP step-up, custom goal inflation, custom glide path.

---

## Contents

1. [What the workbook is](#1-what-the-workbook-is)
2. [Sheet map and flow](#2-sheet-map-and-flow)
3. [Modelling conventions (read this first)](#3-modelling-conventions-read-this-first)
4. [Assumptions and hard-coded constants](#4-assumptions-and-hard-coded-constants)
5. [Step 1: age gate and starter advice](#5-step-1-age-gate-and-starter-advice-)
6. [Step 2: retirement inputs](#6-step-2-retirement-inputs-)
7. [Retirement corpus: the bucket method](#7-retirement-corpus-the-bucket-method-)
8. [Step 3: retirement SIP, glide path and results](#8-step-3-retirement-sip-glide-path-and-results-)
9. [Step 4A: one-time goals](#9-step-4a-one-time-goals-)
10. [Step 4B: recurring goals](#10-step-4b-recurring-goals-)
11. [Steps 6A/6B: cash flow and the unified portfolio](#11-steps-6a6b-cash-flow-and-the-unified-portfolio-)
12. [Drawdown tools: income flooring, DIY buckets, annuity laddering](#12-drawdown-tools-income-flooring-diy-buckets-annuity-laddering)
13. [Macros (VBA): what the buttons do](#13-macros-vba-what-the-buttons-do)
14. [Worked example: the sample file, reproduced](#14-worked-example-the-sample-file-reproduced)
15. [Confirmed quirks and bugs](#15-confirmed-quirks-and-bugs)
16. [State of the sample file](#16-state-of-the-sample-file)
17. [Notes for our application (BRD mapping)](#17-notes-for-our-application-brd-mapping)
18. [Advisory guidance in the workbook (summarised)](#18-advisory-guidance-in-the-workbook-summarised)

---

## 1. What the workbook is

A single-user Excel planner for **resident Indian** individuals or couples. It answers:

1. **How big a retirement corpus do I need?** It sizes a "bucket" portfolio that pays inflation-rising expenses until the younger spouse turns 90.
2. **How much must I invest each month (or as a lump sum) to get there?** The answer follows a glide path that moves from equity to fixed income as retirement approaches.
3. **Same for up to 6 one-time goals and 4 recurring goals.**
4. **Can I afford all of it?** It builds a year-by-year cash flow of income, expenses, EMIs and all the SIPs, and flags red years.
5. **Optional drawdown tools:** income flooring with an annuity, a DIY bucket designer and an annuity ladder.

It has exactly **two asset classes**: *equity* and *fixed income* (FD, debt funds, EPF, PPF, NPS with C+G only). All returns are **post-tax** assumptions. There is no tax engine, apart from a rough slab calculation in the annuity-laddering sheet.

Several results are produced by **Excel Goal Seek inside VBA macros** (the "Click to find the investment amt required" buttons). So the monthly-investment cells hold typed-in numbers, not formulas, and they're stale until the button is clicked again ([section 16](#16-state-of-the-sample-file)).

---

## 2. Sheet map and flow

| # | Sheet | Visible | Role |
|---|---|---|---|
| 0 | Read Me First | yes | Licence, disclaimer, "green cells are inputs". No formulas. |
| 1 | Step 1 | yes | Ages, marital status, "plan other goals?" Starter advice if 25 or under. |
| 2 | Step 2 Retirement Inputs | yes | Expenses, retirement age, step-up, current investments, salary, post-retirement income. |
| 3 | Step 3 Retirement Planning | yes | Net corpus, monthly investment (Goal Seek), glide path, bucket split; post-retirement health check if already retired. |
| 4 | Step 4A Other goals | yes | Up to 6 one-time goals: future cost, SIP or lump sum (Goal Seek), glide path. |
| 5 | Step 4B Other goals (recurring) | yes | Up to 4 recurring goals (school fees, holidays): closed-form SIP per occurrence. |
| 6 | Step 5 Other Goals- Plan | yes | Product guidance text only. No formulas. |
| 7 | Step 6A Cash Flow | yes | Picks which goals go into the cash flow; independent vs unified portfolio. |
| 8 | Step 6B Cash Flow | yes | Year-by-year income/expense/investment table; unified portfolio projection (Goal Seek). |
| 9 | DIY Bucket calculator | **hidden** | Revealed by `Ctrl+D`. Design your own bucket returns when the corpus is short. |
| 10 | low stress buckets | yes | **Engine** for the retirement corpus (default method). |
| 11 | income flooring | yes | Same engine, with part of the income guaranteed by an annuity. |
| 12 | annuity laddering | yes | Stand-alone: buy an annuity every 10 years instead of buckets. |
| 13 | Settings | yes | All assumptions, bucket tenures and growth rates, glide-path segment maths. |

```
Step 1 (ages) ──► Step 2 (retirement inputs) ──► low stress buckets / income flooring (corpus engine)
                                                        │
                                                        ▼
                                  Step 3 (net corpus ─► Goal Seek monthly SIP, glide path)
Step 1 "other goals?" ──► Step 4A (one-time goals, Goal Seek) ─┐
                          Step 4B (recurring goals, closed form)┼─► Step 6A (select goals) ─► Step 6B (cash flow,
Settings (assumptions, glide-path segments) ───────────────────┘                                unified Goal Seek)
```

**Under-26 path (VBA `Worksheet_Change` on Step 1).** If the age in `Step 1!D7` is under 26, the macro hides Steps 2 and 3. If "plan other goals" is Yes, it unhides the goal sheets and **renames** them "Step 2A Other goals", "Step 2B Other goals (recurring)" and "Step 3 Other Goals- Plan". At 26 or over it restores the normal names and shows everything except the DIY sheet. So the "Step 2A…" names in some macros are not typos.

---

## 3. Modelling conventions (read this first)

These rules apply everywhere unless a section says otherwise. Getting them right is what makes our numbers match Freefincal's.

| Convention | Detail |
|---|---|
| **Time step** | Annual. Each row is one year. |
| **Monthly SIP** | Modelled as `12 × monthly` invested **at the start of the year**, earning that year's full return: `Corpus_y = (Corpus_{y-1} + 12 × SIP_y) × (1 + r_y)`. No monthly compounding. *(Exception: Step 4B uses an end-of-year annuity formula; see [section 10](#10-step-4b-recurring-goals-).)* |
| **Step-up** | `SIP_y = SIP_1 × (1 + step-up)^(y-1)`, applied once a year. |
| **Lump sum** | Invested at the start of year 1 of investing: `Corpus_y = Corpus_{y-1} × (1 + r_y)`. |
| **Portfolio return** | `r_y = equity% × equity return + (1 − equity%) × fixed-income return`. Rebalanced every year (implicitly). |
| **Returns** | Post-tax, flat (no volatility). |
| **Inflation** | `Future cost = Today's cost × (1 + i)^n`. |
| **Ages** | "Age at end of current year". For couples, Step 1 takes the **older** spouse's age in `D7` and the **younger** spouse's age in `F8`. Retirement timing follows the older spouse; longevity follows the younger. |
| **Years in retirement** | `Settings!C10 = life expectancy (90) − max(current age, retirement age) + (age gap, if married and spouse is younger)`. Sample: 90 − 60 + 2 = **32**. |
| **Rounding** | Bucket tenures and glide-path segment lengths use Excel `ROUND`, which rounds halves **up** (8.5 → 9). Banker's rounding (Python's default `round`) gives different tenures and breaks every downstream number. |
| **Padding** | Unused years return `NA()` so charts skip them. `#N/A` in the sheets is intentional. |
| **Solving** | "Required SIP" and "required lump sum" are found by Goal Seek: guess 10,000, then adjust until the projected corpus at the last year equals the target. Any root-finder (or the closed form, where one exists) reproduces it. |

---

## 4. Assumptions and hard-coded constants

### 4.1 Assumptions on the Settings sheet (user-editable)

| Cell | Default | Meaning | Used by |
|---|---|---|---|
| `Settings!C3` | 7 (%) | Inflation **before** retirement | Retirement expense at retirement; 6B expenses |
| `Settings!C4` | 90 | Life expectancy (of younger spouse) | Years in retirement; 6B horizon |
| `Settings!C5` | 6 (%) | Inflation **during** retirement | All bucket engines |
| `Settings!C7` | 10% | Equity return, post-tax | Retirement accumulation; buckets |
| `Settings!C8` | 7.5% | Fixed-income return, post-tax | Retirement accumulation; buckets |
| `Settings!H7` | 4% | Post-tax annuity rate | Income flooring |
| `Settings!B13:B16` | 5% each | "Bucket ladder return": return earned **inside** a bucket while it pays out | All bucket engines |
| `Settings!K18` | Y | Use reduced returns after retirement | Bucket growth rates |
| `Settings!C36` | 10% | Recurring-goal inflation | Step 4B |
| `Settings!C37` | 7% | Recurring-goal return | Step 4B |
| `Settings!C39/C51/…/C99` | 10% | One-time goal inflation (goals 1–6) | Step 4A (unless overridden per goal) |
| `Settings!C40/C52/…/C100` | 10% | Goal equity return | Step 4A |
| `Settings!C41/C53/…/C101` | **6%** | Goal fixed-income return (**not** 7.5%) | Step 4A |
| `Settings!C42/C54/…/C102` | 7% | Goal tax-free fixed-income return (current holdings only) | Step 4A |
| `Settings!B111` / `B112` | 10% / 7% | Unified portfolio equity / fixed-income return | Step 6B |
| `Settings!C116:C120` | 20% each | Share of a goal's corpus withdrawn in each of the 5 years before it falls due | Step 6B unified |
| `Settings!D115` | 60% | Equity share of each unified withdrawal | Step 6B unified |

`Step 2!B10:B12` echo the retirement returns: equity = `C7`, taxable fixed income = `C8 − 1%` (6.5%), tax-free fixed income = `C8` (7.5%). These apply to **current** retirement holdings only.

`Settings!S2:U12` (age vs a two-column split) is not used by any formula. It only feeds a chart titled "Equity Exposure after retirement".

### 4.2 Numbers hard-coded inside formulas

| Constant | Where | Meaning |
|---|---|---|
| 15 years | `Settings!E13`, `G12` | Income bucket covers the first 15 years of retirement (minimum) |
| 40% / 50% / 25% / 20% / 15% | `Settings!E14:G16` | Bucket-tenure split rules ([section 7.2](#72-bucket-tenures-settingse13e16)) |
| 20% / 40% / 50%, 30% / 50% / 70%, 70% / 100% | `Settings!C20:C22` | Equity share of the low, medium and high-risk buckets, by retirement length |
| −1% / −2% | `Settings!L19` | Return haircut after retirement if retirement is ≥10 / ≥20 years away |
| 5% | `low stress buckets!F13` | Emergency corpus in retirement = 5% of the larger of required corpus and corpus in hand |
| 60% / 20% | `Settings!E25`, `G25` | Retirement glide path: start equity (if ≥10 yrs away) / end equity (if retiring at 60+) |
| 50% / 40% / 30% | `Settings!C26:C28` | Glide-path segment lengths |
| 0 – 70% table | `Settings!E45`, `G45` | Goal glide-path start/end equity by horizon and flexibility |
| 0.00001% | Step 4B `G5` etc. | Nudge that avoids division by zero when return = step-up |
| 5 × 20%, 60/40 | Step 6B `Q:Z` | Unified withdrawals |
| 18% | `annuity laddering!I15:I20` | "GST" added to the annuity premium |
| 1% a year | `annuity laddering!E16:E20` | Assumed annual decline in annuity rates |
| Slabs: ₹5L / ₹10L, 20% / 30%, 4% cess, ₹12,500 / ₹1,12,500 | `annuity laddering!V1`, `V4` | Effective tax rate on annuity income (old regime) |
| 60%, 6% | `DIY Bucket calculator!B41`, `E41` | Fallback: annuitise 60% of corpus at 6% |
| 10 years | Step 6A `Q47:Q53` | Only goals ≥10 years away may join the unified portfolio |
| ≤ 25 / < 75 | `Step 1!C9` | Starter advice band / "consult a human" cut-off |

---

## 5. Step 1: age gate and starter advice 📖

**Inputs:** `D7` your age (older spouse if married; dropdown 18–80), `F7` married Yes/No, `F8` younger spouse's age, `D23` "plan any other goal?" Yes/No.

- `R2 = |D7 − F8|`: the age gap, used to time retirement in Step 6B. It's computed even when `F7` = No ([section 15](#15-confirmed-quirks-and-bugs)).
- Age ≤ 25: shows generic starter advice instead of a retirement plan:
  - invest 150% of your EPF/NPS contribution in an equity fund (roughly 60/40 equity/fixed income), or 20–25% of gross income;
  - pick one of three fund styles (index, Nifty Next 50 index, or a balanced fund).
- Age 26–74: go to Step 2. Age 75+: "consult a human adviser".

---

## 6. Step 2: retirement inputs 📖

| Cell | Input | Notes |
|---|---|---|
| `B3` | Monthly expenses that continue in retirement | Exclude EMIs, school fees |
| `B4` | Annual expenses that continue in retirement | Insurance premiums, AMCs |
| `B6` | Retirement age (dropdown 26–60) | "Max 60" |
| `B9` | Annual step-up of the retirement SIP | |
| `B14` / `B15` / `B16` | Current equity / taxable fixed income / tax-free fixed income earmarked for retirement | |
| `B17`, `B18` | Lump sums at retirement (gratuity etc.), after tax | Added at face value |
| `B24`, `B25` | Monthly take-home + EPF/NPS; salary growth | Used only in Step 6B |
| `B32/B33`, `B36/B37`, `B40/B41` | Up to 3 post-retirement income streams: current annual amount and growth | |
| `F32:G32`, … | Start and stop year *within retirement* for each stream | |
| `D44` | Policy maturities after retirement | Subtracted straight from the gross corpus |
| `C48:I76` | "Flexible post-retirement income" grid (income you expect in each retirement year) | **Not read by any formula.** Dead input; `D44` is the only cell in this area that counts. |

**Derived values**

```
B5  current age            = Step 1!D7 (blank if < 26)
B7  years to retirement    = max(0, B6 − B5)
B8  avg monthly expense    = (12 × B3 + B4) / 12
C14 FV equity              = B14 × (1 + 10%)^B7
C15 FV taxable FI          = B15 × (1 + 6.5%)^B7
C16 FV tax-free FI         = B16 × (1 + 7.5%)^B7
C17, C18                   = B17, B18                       (no growth)
C32 income 1 at retirement = B32 × (1 + B33)^B7             (same for C36, C40)
```

Post-retirement income only reduces the bucket withdrawals ([section 7](#7-retirement-corpus-the-bucket-method-)). The sheet warns that anyone more than ~10 years from retirement should leave these at zero.

---

## 7. Retirement corpus: the bucket method ✅

Implemented on **low stress buckets** (the default). With `Step 3!B8` = Yes, the **income flooring** variant is used instead ([section 12.1](#121-income-flooring-)).

### 7.1 Idea

Retirement is split into four consecutive **buckets**:

| Bucket | Name | Pays expenses in years | Grows before it starts paying at | Earns while paying out |
|---|---|---|---|---|
| 0 | Income | 1 … 15 | n/a (starts paying immediately) | ladder return 5% |
| 1 | Low risk | 16 … 15+t1 | `b1r` (≈7%) | 5% |
| 2 | Medium risk | next t2 years | `b2r` (≈7%) | 5% |
| 3 | High risk | last t3 years | `b3r` (≈8%) | 5% |

Each bucket must hold, on the day it starts paying, the present value (at the 5% ladder return) of the expenses it will cover. Buckets 1–3 are set up at retirement with a smaller amount that grows at their own rate until they're needed.

### 7.2 Bucket tenures (`Settings!E13:E16`)

Let `T` be the years in retirement and `ROUND` be Excel rounding (halves up).

```
t0 = 15                                   (capped at T)
if ROUND(0.4 × T) < 15:                   # typical: T up to ~36
    t1 = ROUND(0.5  × (T − 15))
    t2 = ROUND(0.25 × (T − 15))
else:
    t1 = ROUND(0.25 × T)
    t2 = ROUND(0.20 × T)
t3 = T − t0 − t1 − t2
```

Sample, T = 32: t1 = ROUND(8.5) = **9**, t2 = ROUND(4.25) = **4**, t3 = **4**.

### 7.3 Bucket growth rates (`Settings!C14:C16`, rows 19–22)

```
haircut      = 2% if years to retirement ≥ 20, 1% if ≥ 10, else 0      (Settings!L19)
eq_ret_post  = equity return − haircut        (10% → 8%)
fi_ret_post  = FI return − haircut            (7.5% → 5.5%)
equity share = low:  20% if T ≤ 25, 40% if T ≤ 35, else 50%
               med:  30% if T ≤ 25, 50% if T ≤ 35, else 70%
               high: 70% if T ≤ 25, else 100%
growth_b     = ROUND(share × eq_ret_post + (1 − share) × fi_ret_post, 2)   # if Settings!K18 = "Y"
             = ROUND(share × eq_ret      + (1 − share) × fi_ret,      2)   # if "N"
```

Sample: low 0.4×8% + 0.6×5.5% = 6.5% → **7%**; medium 6.75% → **7%**; high **8%**.

### 7.4 Corpus maths

```
E0  = (12 × Step2!B3 + Step2!B4)                  # annual expense today       (LSB!B6)
E1  = E0 × (1 + infl_pre)^(years to retirement)    # first-year retirement need (LSB!F6)
Expense in retirement year y (y = 0,1,2…) = E1 × (1 + infl_post)^y               (LSB!AZ)
Net need in year y = Expense_y − post-retirement income_y − (goal SIPs still due in that year × 12)

For bucket b, covering years s_b … s_b + t_b − 1:
  Corpus_b (at its start) = Σ_{j=0}^{t_b−1}  max(0, NetNeed_{s_b+j}) / (1 + ladder)^j      (LSB!M5, R5, W5, AB5)
  Investment_b (at retirement) = Corpus_b / (1 + growth_b)^{s_b}                           (LSB!M6, R6, W6, AB6)

G25  = Σ_b Investment_b                                   # total bucket corpus at retirement
F13  = 5% × max(corpus already in hand, G25)              # emergency corpus in retirement
F9   = G25 + F13 − Step2!D44                              # GROSS corpus required   → Step 3!B12
Net  = max(0, F9 − Σ Step2!C14:C18)                       # NET corpus required     → Step 3!B11
```

Note: each expense is discounted from the **start** of its year (index `j` starts at 0), so expenses are treated as paid at the start of each year.

**Post-retirement income streams** (`LSB!AE:AG`). Each stream starts in its start year at its value at retirement, grows at its own rate, and stops after its stop year. In buckets 1–3 the running value carries over from the maximum reached in the previous bucket.

**Goal investments still running after retirement** (`LSB!AH`, `AM`, `AR`, `AW`). The monthly totals from Step 6B columns O and M for that year, × 12, are added to that year's need. This is how goals that outlast retirement raise the retirement corpus.

### 7.5 Post-retirement asset allocation (`LSB!C41:D41` → `Step 3!B21:B22`)

```
equity% after retirement = Σ_b (Investment_b × equity share_b) / G25    (income bucket = 0% equity)
```

Sample: **24.4% equity / 75.6% fixed income**. Step 3 warns not to exceed this across all buckets.

---

## 8. Step 3: retirement SIP, glide path and results ✅

### 8.1 Pre-retirement glide path (`Settings!C25:G28`)

Let `T` = years to retirement.

```
start_eq = 60%                   if T ≥ 10, else end_eq          (Settings!E25)
end_eq   = 20%                   if retirement age ≥ 60, else post-retirement equity% (section 7.5)
s1 = ROUND(0.5×T) if T > 20 else ROUND(0.4×T)        # hold start_eq
s2 = ROUND(0.3×T)                                    # glide to the midpoint
s3 = T − s1 − s2                                     # glide to end_eq
mid = (start_eq + end_eq)/2;  d2 = (start_eq − mid)/s2;  d3 = (mid − end_eq)/s3
equity%_y = start_eq                        if start_eq = end_eq or y ≤ s1
          = equity%_{y−1} − d2              if y ≤ s1 + s2
          = equity%_{y−1} − d3              otherwise
```

Sample (T = 30): 60% for years 1–15, falling about 2.2 points a year to 40% by year 24, then about 3.3 points a year to 20% at year 30.

The user may instead type a custom equity % for each year in `Step 3!C154:C203` by setting `B146` = Yes. **The sample file has this switched on** ([section 16](#16-state-of-the-sample-file)).

### 8.2 Accumulation and the required SIP (`Step 3!F:N`)

```
r_y      = equity%_y × 10% + (1 − equity%_y) × 7.5%            (Settings!C7, C8)
SIP_y    = SIP_1 × (1 + step-up)^(y−1)                          (M column; step-up = Step2!B9)
Corpus_1 = 12 × SIP_1 × (1 + r_1)
Corpus_y = (Corpus_{y−1} + 12 × SIP_y) × (1 + r_y)
Solve SIP_1 so that Corpus_T = Net corpus (Step 3!B11)          (macro "Retirement": Goal Seek on M2)
```

Monthly split (`V`, `W`) = `SIP_y × equity%_y` and `SIP_y × (1 − equity%_y)`. The fixed-income leg is meant to include EPF/NPS contributions. Current holdings are assumed to grow separately at their own rates ([section 6](#6-step-2-retirement-inputs-)); the glide path applies to new money only.

### 8.3 What Step 3 shows (driven by conditional formatting)

Two flags decide which blocks are visible. Hidden blocks are white text on white.

- `AC1 = 1` if not yet retired (`B5 ≠ 0`).
- `AB1 = 1` if corpus in hand ≥ gross requirement, else 2.

| Situation | Visible block |
|---|---|
| Not retired | Rows 42+: required SIP, glide-path chart, year-by-year schedule, product notes |
| Retired, corpus sufficient | Rows 15–34: emergency corpus, post-retirement allocation, bucket amounts |
| Retired, corpus insufficient | Rows 35–41: health check (below) |

**Retired health check** (rows 35–41):

```
B36 = income-bucket corpus + emergency corpus                 # "first 15 years" money
B37 = corpus in hand
if B37 ≤ B36 → advise buying an annuity, keeping the emergency corpus
else B38 = B37 − B36 (excess); B39 = Σ buckets 1–3 investment needed
     BZ1 = B39/B38 − 1     # total growth needed on the excess over 15 years
     BZ1 > 20%                  → "too high: consider an annuity / see a fee-only planner"
     BZ1 ≤ 20% and age < 65     → "invest the excess with little risk"
     otherwise                  → "you can take some risk; see a planner"
```

**Bucket amounts shown** (`B25`, `B29:B31`) = the larger of the required investment and that bucket's share of (corpus in hand − emergency). For someone not yet retired, this is simply the required investment.

---

## 9. Step 4A: one-time goals ✅

Six identical blocks, starting at rows 2, 55, 109, 162, 215 and 268 (+53 or +54 rows each). Goal 1's cells are shown here.

| Cell | Input |
|---|---|
| `B2` | Goal name |
| `B3` | Flexible? (can it be delayed?) Yes/No. Changes the glide path. |
| `B4` | Years until the money is needed (named `ygoal1` for goal 1) |
| `B5` | Years until investing starts (0 = now) |
| `B6` | Cost today |
| `B7` / `B8` | Override inflation? / custom inflation 0–21% (default `Settings!C39` = 10%) |
| `B13` / `B14` / `B15` | Current equity / taxable FI / tax-free FI earmarked for the goal |
| `B16` | Lump sum expected near the goal date (e.g. a policy payout) |
| `B17` | Annual step-up of the SIP |
| `T1`, `S3:S51` | Use your own glide path? and the custom equity % per year |

```
B9   future cost        = B6 × (1 + inflation)^B4
B19  FV current holdings = B13×(1+10%)^(B4−B5) + B14×(1+6%)^(B4−B5) + B15×(1+7%)^(B4−B5)
B18  net corpus (goal1)  = B9 − B16 − B19        (0 if B9 < 0)
T    investing years     = B4 − B5               (rows E3… run 1..T)
```

**Goal glide path** (`Settings!C44:G48` for goal 1; one block per goal):

| Years of investing T | Start equity (not flexible) | Start equity (flexible) | End equity (not flexible) | End equity (flexible) |
|---|---|---|---|---|
| ≤ 5 | 0% | 10% | 0% | 10% |
| 6–7 | 10% | 20% | 0% | 20% |
| 8–10 | 30% | 40% | 0% | 20% |
| 11–15 | 50% | 60% | 0% | 20% |
| > 15 | 60% | 70% | 0% | 20% |

```
s1 = ROUND(0.5×T) if T > 20 else max(1, ROUND(0.4×T))
s2 = max(1, ROUND(0.3×T));   s3 = max(0, T − s1 − s2)
mid, d2, d3 and the year-by-year stepping as in section 8.1 (d3 uses max(s3, 1))
```

**Accumulation** uses equity 10% and fixed income **6%**:

```
r_y = equity%_y × 10% + (1 − equity%_y) × 6%
SIP path:   J_1 = 12·I_1·(1+r_1);   J_y = (J_{y−1} + 12·I_y)·(1+r_y);   I_y = I_1·(1+B17)^(y−1)
Lump path:  N_1 = M_1·(1+r_1);      N_y = N_{y−1}·(1+r_y)
Goal Seek (macro OtherGoalsN): I_1 so that J_T = B18; M_1 so that N_T = B18.
```

The lump sum is invested **when investing starts** (year `B5`), not today. `B25` and `B27` show both answers, with negatives floored at 0. If `B5 ≥ B4`, the macro sets both to 0 with a warning. If `B4` is later than retirement, it warns that the investing eats into retirement income.

---

## 10. Step 4B: recurring goals 📖

Four blocks (goal 1 at `A2:H35`, goal 2 at `J2:Q35`, goals 3 and 4 at rows 38–71). For goal 1:

| Cell | Input |
|---|---|
| `B4` | Years from now until first needed |
| `B5` | Then every N years |
| `B6` | Number of occurrences |
| `B7` | Cost today |
| `B8` | Inflation (default `Settings!C36` 10%) |
| `B9` | Post-tax return (default `Settings!C37` 7%) |
| `B10` | Annual step-up of the SIP |

Occurrence table: `D` = occurrence number, `E` = calendar year, `F` = amount, `G` = monthly SIP, `H` = year investing starts.

```
E_1 = this year + B4;     E_k = E_{k−1} + B5
F_k = B7 × (1 + B8)^(E_k − this year)
n_1 = B4;  n_k = B5                           (each occurrence is funded by its own SIP since the previous one)
G_k = F_k × (r − g) / (12 × ((1+r)^n − (1+g)^n))                 # r = B9, g = B10
      ÷ (1 + r) additionally if typegr1 = 1  (annuity due; the cell is blank, so not used)
H_k = E_k − n_k
```

This is the closed-form future value of a growing annuity with **end-of-year** payments: `FV = A·((1+r)^n − (1+g)^n)/(r − g)` with `A = 12 × G`. That's a **different timing convention** from Steps 3 and 4A, which pay at the start of the year. `±0.00001%` is added to r − g so that r = g doesn't divide by zero.

**Calendar view** (`Z:AQ`): for each year from this year to +156, each goal's monthly SIP is the occurrence that starts that year, otherwise last year's SIP × (1 + step-up). It stops the year before the last occurrence. `AQ` sums the goals ticked "Yes" in `Step 6A!A15:A18`. Both `E` and `Z` use `YEAR(TODAY())`, so the calendar shifts every new year.

---

## 11. Steps 6A/6B: cash flow and the unified portfolio 📖

### 11.1 Step 6A: selecting goals

- **Rows 7–13:** retirement plus the 6 one-time goals. Each goal has an "include?" (`A8:A13`) and "Monthly / Lump sum" (`B8:B13`) switch. They pull: investing start year, year needed, net corpus, initial SIP, step-up, lump sum.
- **Rows 15–18:** include each recurring goal?
- **Rows 47–53 (unified portfolio):** a goal qualifies only if it's included, monthly and **≥ 10 years away**. Retirement qualifies automatically when ≥ 10 years away. Withdrawals for a goal start **5 years before** it's needed (`E47 = D47 − 5`).

### 11.2 Step 6B: year-by-year cash flow (independent portfolios)

One row per year (`A` = year index 0, 1, …; `B` = younger spouse's age, up to `Settings!C4 − 1`).

```
D  retirement SIP for the year   = Step 3 schedule (M2, M3, …): stepped up, ends at retirement
E–J goal SIPs                    = start in the goal's investing-start year at its initial SIP,
                                   grow by the goal's step-up, stop in the year the money is needed
K  monthly income                = Step2!B24 growing at Step2!B25 until the OLDER spouse reaches
                                   the retirement age; from retirement onward K = L
L  monthly expenses              = Step2!B8 growing at pre-retirement inflation, then post-retirement inflation
M  recurring-goal SIPs           = Step 4B AQ (calendar total)
N  EMIs / other liabilities      = typed in per year (input column)
O  total SIPs (non-recurring)    = Σ D:J
```

**Affordability test (conditional format on column O).** Red when:

```
K > 0  and  K − L − M − N − O < 0          # income − expenses − recurring SIPs − EMIs − goal SIPs < 0
```

This red-year flag is the workbook's only "can you afford it?" check. It's the precursor of BRD FR-CAL-05 (required investment vs investable surplus by year). Column N is greyed out (white) from the retirement age onward.

### 11.3 Step 6B: unified portfolio

All qualifying goals share **one** portfolio, funded by a single stepped-up SIP:

```
AA_0  annual investment = 12 × Y3;   AA_y = AA_{y−1} × (1 + Y1)       (Y1 = step-up input)
       (only while year ≤ the furthest goal's year needed)
Withdrawal for goal g in years (W_g+1 … W_g+5), where W_g = year needed − 5:
       20% × goal's net corpus each year          (Settings!C116:C120; not discounted or inflated)
       split 60% equity / 40% fixed income         (Settings!D115)
AB/AC  glide path: Settings!C123:G126 (same segment maths, horizon = furthest goal,
       start 60% if ≥ 10 years, end 20%)
AD     r = equity% × 10% + (1 − equity%) × 7%     (Settings!B111, B112)
AE     Corpus_0 = (Y2 + AA_0 − X_0) × (1 + AD_0);   Corpus_y = (Corpus_{y−1} + AA_y − X_y) × (1 + AD_y)
Goal Seek (macro "Unified"): Y3 so that Corpus = 0 in the final year.
```

If the corpus goes negative in any year (`BF` flags), the macro tells the user to drop goals with large withdrawals. The author advises against this approach ([section 15](#15-confirmed-quirks-and-bugs) lists the bugs in it).

---

## 12. Drawdown tools: income flooring, DIY buckets, annuity laddering

### 12.1 Income flooring ✅

Same engine as section 7, with one change. Part of the first-year need is guaranteed for life by a **level** (non-indexed) annuity:

```
Floor   = (first-year need − post-retirement income) × floor%          (floor% = Step 3!B9; L51)
Annuity corpus F12 = Floor / annuity rate (Settings!H7, 4%)
Each year's need in every bucket is reduced by the constant Floor (floored at 0 after discounting)
Gross corpus F9 = Σ bucket investments + 5% emergency + F12 − maturities
```

Sample (100% floor, 4%): annuity corpus ₹12.37 cr; gross corpus **₹20.18 cr**, against ₹15.49 cr for plain buckets.

### 12.2 DIY Bucket calculator 📖 (hidden; `Ctrl+D`)

For retirees whose corpus is short. It uses the same engine but lets the user raise the growth return of buckets 1–3 (`B32:B34`, default 8%, 9%, 10%) until the total fits the money available:

```
Available B12 = (Σ Step2!C14:C19 + Step2!D44) × 95%        (5% kept as emergency)
Required  C18 = LSB!G25 − Step2!D44;  Shortfall B19 = C18 − B12
Equity needed in bucket b E32:E34 = (target return − FI return) / (equity return − FI return)   (B23 = 10%, B24 = 7%)
Total equity E36 = investment-weighted average (red if > 50%); total C36 green if ≤ available, red if not
Fallback: emergency 5%; buy an annuity of max(60% × corpus, L16 / 6%); invest the rest 40–50% equity
```

### 12.3 Annuity laddering ✅ (stand-alone, not linked to cash flow)

Buys a life annuity at retirement and then **every 10 years** (ages 60, 70, 80, 90; none after 90). Each annuity covers the gap left by the earlier ones:

```
Tax rate t = old-regime slab on the first-year expense:
   ((1,12,500 + (E − 10L) × 30%) × 1.04)/E  if E > 10L;   ((12,500 + (E − 5L) × 20%) × 1.04)/E  if 5L < E ≤ 10L;  else 0
Annuity k (k = 0..5), bought at the start of decade k:
   annual amount A_k = max over that decade of (expense_y − Σ earlier annuities)
   rate_k = current quoted rate_k × (1 − 1%)^(10k)          (rates assumed to fall 1% a year)
   post-tax rate = rate_k × (1 − t)
   corpus at purchase H_k = A_k / post-tax rate;   premium I_k = H_k × 1.18 ("GST")
   money needed today L_k = I_k / (1 + K_k)^(10k)            (K_k = return earned while waiting)
Total = Σ L_k;  + 5% emergency
```

The sheet then compares this total with the plain-bucket corpus and the income-flooring corpus. Sample: **₹36.88 cr**, 138% more than buckets.

---

## 13. Macros (VBA): what the buttons do

| Macro | Trigger | Behaviour |
|---|---|---|
| `Retirement` | Step 3 button | If already retired (`B5 ≤ 0`): sets `M2 = 0` and recommends an annuity if the corpus can't fund 15 years. Otherwise: `M2 = 10000`, then **Goal Seek** the year-end corpus cell (column N, row `P1`) to equal `B11` by changing `M2`; then rescales the chart axes. |
| `OtherGoals1`…`6` | Step 4A goal buttons | Warn if the goal falls after retirement. If start ≥ need: set SIP and lump sum to 0 and warn. Else Goal Seek column J at row `N1` to `B18` by changing `I3` (SIP), and column N to `B18` by changing `M3` (lump sum). Then tick the goal "yes" in Step 6A. |
| `Unified` | Step 6B button | `Y3 = 1000`; Goal Seek column AE at row `BS1` to 0 by changing `Y3`. If any year goes negative, it shows a message. |
| `DIYBuckets` | `Ctrl+D` | Unhides the DIY sheet and copies the low-stress bucket returns into it as values. |
| `Resetall` | Step 1 button "Reset all inputs and begin fresh!" | Meant to clear inputs across Steps 1–6 and reset dropdowns (age 26, retire 60, "No"s). Its Step 4A cell list matches an **older layout**: it skips cost today (`B6`) and current holdings (`B13:B15`), clears the inflation-override switch (`B7`), writes "No" into the custom-inflation % cell (`B8`), and wipes the formula in `B11` (quirk #7). |
| `Worksheet_Change` (code module `Sheet3` = Step 1) | Any edit on Step 1 | Shows, hides and renames sheets by age ([section 2](#2-sheet-map-and-flow)). |
| `Auto_Open` | Opening the file | Shows a "you agree to the terms" message. |
| `Workbook_BeforeSave` | Save | Blocks "Save As" to other formats. |

Full source: [formula reference, VBA section](Freefincal_Formula_Reference.md#vba-macro-source).

---

## 14. Worked example: the sample file, reproduced

Inputs saved in the file: age 30, spouse 28, married, retire at 60; expenses ₹50,000 a month plus ₹50,000 a year; SIP step-up 10%; no current retirement savings; no post-retirement income; default Settings.

| Quantity | Workbook | Our re-implementation |
|---|---|---|
| Years in retirement | 32 | 32 |
| First-year retirement expense | ₹49,47,966 a year | ₹49,47,966 |
| Bucket tenures | 15 / 9 / 4 / 4 | 15 / 9 / 4 / 4 |
| Bucket growth rates | 7% / 7% / 8% | 7% / 7% / 8% |
| Corpus at bucket start | ₹7.94 cr / 11.09 cr / 8.13 cr / 10.26 cr | identical |
| Investment at retirement | ₹7.94 cr / 4.02 cr / 1.60 cr / 1.19 cr | identical |
| Emergency corpus (5%) | ₹73.7 lakh | identical |
| **Gross = net corpus** | **₹15,48,61,223** | **₹15,48,61,223** |
| Post-retirement equity | 24.40% | 24.40% |
| **Starting retirement SIP** (custom glide path in file) | **₹28,674.50 a month** | **₹28,674.50** |
| Starting SIP with the *default* glide path | n/a (not cached) | ₹29,934.39 |
| Income-flooring gross corpus (100% floor) | ₹20,18,28,716 | ₹20,18,28,716 |
| Annuity-ladder total incl. emergency | ₹36,87,84,522 | ₹36,87,84,522 |

**One-time goal** (goals 2, 3, 4 and 6 in the file): ₹25 lakh today, needed in 20 years, investing starts in 5 years, 10% inflation, ₹50,000 each in equity, taxable FI and tax-free FI, no step-up.

| Quantity | Value |
|---|---|
| Future cost | ₹1,68,18,750 |
| FV of current holdings (grown over 15 years) | ₹4,66,642 |
| Net corpus | ₹1,63,52,108 |
| Glide path (15 investing years) | 50% for 6 years → 25% over 5 years → 0% over 4 years |
| **Monthly SIP** | **₹50,273.89** (workbook = ours) |
| **Lump sum at start of investing** | **₹56,32,031** (workbook = ours) |

Goals 1 and 5 in the file show ₹48,114 / ₹53.1 lakh. Those are **stale**: their projected corpus (₹1.565 cr) doesn't reach their own target (₹1.635 cr), so the button wasn't re-clicked after an input changed.

---

## 15. Confirmed quirks and bugs

Each item was checked on the actual cells, not inferred from the first cell of a pattern. **Don't copy these into our application.** Document the deviation when our results differ.

| # | Where | What happens | Effect |
|---|---|---|---|
| 1 | Step 4A `B19` (all goals) | Current goal holdings grow for `B4 − B5` years (years of **investing**), not `B4` (years to goal) | Understates existing assets when investing starts later; overstates the required SIP |
| 2 | Step 6B `Y8:Z108` | In `OR(A8=$BD$1, …, $BD$1+4)` the last test lacks `A8=`. `$BD$1+4` is never 0, so the test is always TRUE. The 7th goal's test also uses `$BD$6+1` instead of `$BD$7+1`. | The year filter does nothing. Results are still right only because the withdrawal (`Q:W`) is already zero outside its 5 years, so `Y = 60% × X` and `Z = 40% × X`. |
| 3 | Step 6A `I48:I53` | Formula reads `'Step 4A Other goals'!#REF!` | Including any non-retirement goal in the unified portfolio makes `Step 6B!Y2` an error |
| 4 | Step 6B `L`, `K` | Retirement timing adds the age gap `Step 1!R2 = \|D7 − F8\|` even when not married (`F7` = No) | Because the gap is an absolute value, single users with a leftover spouse age always retire **early** in the cash flow |
| 5 | `annuity laddering!I15:I20` | Premium × 1.18: an 18% "GST" is hard-coded | Not checked against current tax rules here. Confirm the GST treatment of annuity premiums before reusing this constant. |
| 6 | `DIY Bucket calculator!B41` | Annuity need uses `L16`, the 7th year's expense, rather than the first year's | Likely an off-by-rows reference |
| 7 | `Resetall` macro | Clears `Step 4A!B11`, `B64`, … which hold **formulas** (`=Settings!C41`). It also targets an older Step 4A layout ([section 13](#13-macros-vba-what-the-buttons-do)). | After a reset the goal fixed-income return is blank (0%), the cost and current holdings are not cleared, and the custom-inflation cell holds the text "No" |
| 8 | Step 4A goal 4 chart | Series ranges start at row 165 instead of 163 | Chart misses the first two years |
| 9 | Step 4A `E4`, Settings `C45` | Goal 1 uses the named range `ygoal1`; goals 2–6 use direct cells | No numeric effect; inconsistent |
| 10 | Conventions | Step 4B pays at the end of the year; Steps 3 and 4A at the start. Goals use a 6% FI return; retirement uses 7.5%. | Same inputs give different answers across sheets |
| 11 | Step 6B `D` | The retirement SIP is copied by row position from Step 3 `M2:M51`. This is correct (it's the stepped-up schedule), but it only lines up because both start at year 1. | Fragile if either table moves |
| 12 | Many defined names | Hundreds of names point to `#REF!` or external workbooks | Unused; ignore |
| 13 | `Step 2!C48:I76` | "Flexible post-retirement income" grid is not read by any formula | Anything typed there is silently ignored |

---

## 16. State of the sample file

Treat cached values as an example, not as defaults:

- `Step 3!B146` = **Yes**: the retirement plan uses the user's custom equity schedule, not the robo glide path.
- Step 4A goals 1 and 5 hold stale Goal Seek results ([section 14](#14-worked-example-the-sample-file-reproduced)).
- Step 4B uses `YEAR(TODAY())`, so its calendar values change when the file is opened in a new year. No recurring goals are filled in.
- Step 6B `Y3` (unified SIP) is blank and the unified section is unused. Including any goal in it would hit the `#REF!` bug ([section 15](#15-confirmed-quirks-and-bugs), #3).
- `Step 3!B8` = No, so income flooring isn't driving Step 3. Its sheet still computes (with a 100% floor).

---

## 17. Notes for our application (BRD mapping)

| BRD item | What Freefincal gives us | Decision or gap for us |
|---|---|---|
| FR-CAL-01 goal maths | Section 9 (future cost, FV of holdings, net corpus, SIP with step-up, lump sum) | Reuse, but fix quirk #1. **Pick a time convention**, because it changes the answer. For the BRD's 6.3 example (₹37.8 lakh in 12 years at 9.5%, 5% step-up): Freefincal's annual start-of-year convention gives **₹11,012/month**, monthly compounding gives about **₹11,478**, and the BRD states ~₹11,300. NFR-08 "Freefincal-matched" tests need the annual convention. |
| FR-CAL-02 retirement corpus | Bucket method (section 7), **not** a single PV annuity at a real return | The BRD's 6.2 wording ("present value … using post-retirement return and inflation") describes a simpler method. Decide which one is the default. Both can be pluggable. |
| FR-CAL-03 / FR-AAL-03 glide path | Sections 8.1 and 9 (3-segment rule) | Reuse as the default rule. Our allocation grid (FR-AAL-01) replaces the hard-coded start/end table. |
| FR-CAL-04 / 05 cash flow and affordability | Section 11.2 and the red-year test | Reuse the structure. Ours adds EMIs from liabilities, premiums from insurance, multiple earners. |
| FR-CAL-06 funding ratio | Not in Freefincal | New |
| FR-CAL-08 independent vs unified | Section 11.3 | Rebuild from the description; don't port the cells (bugs #2, #3) |
| FR-CAL-09 drawdown aids | Section 12 | Phase 2. Fix the GST constant (#5). |
| FR-ASM (assumptions master) | Section 4 | Every constant in 4.1 **and** 4.2 should become a versioned assumption, not code |
| FR-MND-01 emergency fund | Only a "5% of corpus" emergency bucket in retirement | Different concept. Our months-of-expenses rule is new. |
| Asset classes | Equity + fixed income only | BRD needs equity / debt / gold / others |
| NRI | Explicitly "resident Indians only" | New |
| Solving | Goal Seek macros | Use closed forms where they exist (section 10) or a numeric root-finder. No user-triggered "click to recalculate". |

---

## 18. Advisory guidance in the workbook (summarised)

Besides the maths, the workbook carries rule-of-thumb advice as text. It's summarised here in our own words. The original wording, cell comments and every external link are in the [formula reference](Freefincal_Formula_Reference.md). Some of it reflects tax rules at the time of writing (for example, debt-fund indexation), so check it before reuse.

**Who it's for (Read Me).** Beginners who want a sense of direction, and people who want to stress-test a plan. The author calls it a rough compass, not a destination finder. Advisers using it must comply with the SEBI rules on robo-advice and must credit the source. The inputs should be reviewed at least once a year.

**Retirement, before retiring (Step 2, Step 3 rows 114–142).**
- Equity: a balanced (hybrid) fund with a consistent record, plus any direct shares.
- Fixed income: EPF (top up through VPF if the allocation needs it), or NPS held as 50% corporate bonds (C) and 50% government bonds (G), or PPF. If not salaried, use a liquid fund or a recurring deposit.
- Each month's total investment, including EPF/NPS, should follow the target split (for example 60/40).
- Review once a year. Small drifts (62/38) can be left alone; larger ones (65/35) should be rebalanced back to target, accepting exit loads or tax.
- EPF, NPS and PPF are illiquid, so topping equity back up from them is hard. Keep part of the fixed income in a liquid or arbitrage fund for flexibility.
- Monthly expenses should exclude EMIs and school fees and carry a safety margin. If there's no employer health cover after retirement, buy a policy now and redo the plan.
- Health insurance is mandatory after retirement. Expect premiums of at least a month's expenses, rising 8–10% a year.
- Goals that fall after retirement are not covered by the retirement plan and must be funded separately.

**Retirement, after retiring (Step 3 rows 15–34, DIY rows 38–49).**
- Keep an emergency corpus partly in a liquid fund and partly in a sweep-in savings account.
- Equity: a balanced fund plus direct shares. Fixed income: keep an existing PPF open or extend it in 5-year blocks, and add liquid or ultra-short funds as needed.
- Don't let total equity across buckets exceed the recommended share (about 24% in the sample). Reduce equity towards zero with age if higher returns aren't needed.
- The buckets need active management.
- If the money falls short of the bucket requirement, avoid chasing returns above 10–12% in more than two buckets, or pushing equity above 50%. Instead:
  - keep a 5% emergency fund;
  - buy an annuity with a large part of the corpus;
  - invest the rest at 40–50% equity.
- For the fixed-income part: in the lowest tax slab, use FDs, the Senior Citizens Savings Scheme or post-office deposits. In higher slabs, put about half to 60% there and the rest in liquid or ultra-short funds.

**Annuities (annuity laddering notes).**
- Government or RBI bonds tend to suit younger retirees; insurance annuities suit older ones.
- Annuity rates fall over time.
- Most annuities have an entry-age limit (around 85).
- The right product depends on age and on whether the annuity must cover a spouse.

**Other goals (Step 4B, Step 5, Step 6A).**
- **Recurring goals:** use a recurring deposit, a sweep-in account or a liquid fund. Arbitrage or equity-savings funds are an option only for those willing to take risk.
- **One-time goals of 3 years or less:** FD or RD for safety, or liquid and ultra-short debt funds.
- **Goals over 3 years:** the same choices, plus arbitrage funds for tax efficiency. Equity exposure goes through an aggressive hybrid fund.
- **Fund selection:** refer to Freefincal's curated "Plumbline" list.
- **Unified portfolio:** the author advises against it. It needs active management, the investment it asks for can become hard to sustain later, and it only allows goals at least 10 years away.
- **Step 4A note on each goal:** the suggested allocation applies to new money only. Existing holdings are assumed to grow as they are, and can gradually be moved to the suggested allocation.

**Under-26 starter advice (Step 1).**
- Invest 150% of your EPF/NPS contribution in an equity fund, or 20–25% of gross income if there's no EPF.
- Aim for about 60–70% equity, using an index fund, a Nifty Next 50 index fund or a balanced fund depending on risk appetite.
- Review at 30.
