# Freefincal reference implementation (test oracle)

`freefincal_ref.py` re-implements the calculations of the Freefincal Robo-Advisory Tool v7.0 workbook in plain Python 3, with no dependencies. `test_freefincal_ref.py` checks it against the values Excel saved in the workbook. Every expected number cites its sheet and cell.

> Source: created using the free robo advisory template available at freefincal.com (Freefincal Robo-Advisory Tool v7.0, Oct 2024, by M. Pattabiraman).

## Run the tests

```powershell
cd reference\freefincal; python -m unittest -v
```

## What it is for

- **A test oracle, not our engine.** It reproduces the workbook as it is, including its quirks: current goal holdings grow over the investing years only, and annuity premiums carry an 18% "GST". Our engine may deliberately differ. When it does, compare against this module and record the difference.
- **Not a technology choice.** The application's stack is still open (BRD section 12, question 10). This lives outside any future source tree on purpose.
- It supports BRD NFR-08 ("covered by automated tests against agreed test cases, including Freefincal-matched examples").

## Coverage

| Calculation | Function | Verified against workbook |
|---|---|---|
| Years in retirement | `years_in_retirement` | ✅ |
| Retirement corpus, bucket method | `retirement_corpus` | ✅ (no current savings, no post-retirement income) |
| Retirement corpus, income flooring | `retirement_corpus(floor_fraction=…)` | ✅ |
| Required retirement SIP | `required_retirement_sip` | ✅ with the sample file's custom equity schedule |
| Default retirement glide path | `retirement_glide_path` | ❌ not in the sample (file uses a custom schedule) |
| One-time goal: future cost, net corpus, glide path, SIP, lump sum | `one_time_goal` | ✅ (non-flexible, no step-up, default inflation) |
| Annuity ladder | `annuity_ladder` | ✅ |

Parameters marked **UNTESTED** in the code match the workbook's formulas but were never exercised by the sample data.

**Not implemented** (no sample data to verify against): recurring goals (Step 4B), the unified portfolio (Step 6B), the DIY bucket calculator, post-retirement income streams, and goal SIPs that continue into retirement.

The model itself is explained in [docs/Freefincal_Knowledge_Base.md](../../docs/Freefincal_Knowledge_Base.md).
