# Developer Overview: Goal-Based Financial Planning Application

**What this is:** everything a developer needs to start designing the system and its class structure: the domain, the requirements that shape the architecture, the entities, the calculation pipeline, and the decisions still open.

**Sources:**
- [Financial_Planning_BRD_v0.1.docx](../Financial_Planning_BRD_v0.1.docx) is the specification ("the BRD").
- [Freefincal_Knowledge_Base.md](Freefincal_Knowledge_Base.md) explains the reference calculations.
- [Freefincal_Formula_Reference.md](Freefincal_Formula_Reference.md) lists every workbook formula.
- [reference/freefincal/](../reference/freefincal/README.md) is a tested Python re-implementation of those calculations, for use as a test oracle.

**Every statement is tagged with where it comes from:**

| Tag | Meaning |
|---|---|
| **[BRD FR-xxx-nn]** / **[BRD §n]** | Stated in the BRD. Binding. |
| **[FF]** | How the Freefincal workbook does it. A reference, not a requirement. |
| **[Inference]** | My reading of what the BRD implies or needs. Open to challenge. |

This document stops at entities, relationships, invariants, lifecycles and the interfaces the BRD itself requires. It doesn't choose a technology stack (BRD §12, question 10 is open) and it doesn't prescribe a class design. Section 6.4 has a short module sketch, labelled as a proposal.

---

## Contents

1. [The product in one page](#1-the-product-in-one-page)
2. [Scope by phase](#2-scope-by-phase)
3. [Users, roles and tenancy](#3-users-roles-and-tenancy)
4. [Domain primer](#4-domain-primer)
5. [Requirements that shape the architecture](#5-requirements-that-shape-the-architecture)
6. [Domain model](#6-domain-model)
7. [Lifecycles](#7-lifecycles)
8. [The calculation engine](#8-the-calculation-engine)
9. [Configuration and assumptions](#9-configuration-and-assumptions)
10. [Data in, data out](#10-data-in-data-out)
11. [Non-functional requirements and their design impact](#11-non-functional-requirements-and-their-design-impact)
12. [Future integrations to leave room for](#12-future-integrations-to-leave-room-for)
13. [Open decisions](#13-open-decisions)
14. [Problems found in the BRD](#14-problems-found-in-the-brd)
15. [Where reference maths exists](#15-where-reference-maths-exists)
- [Appendix: full requirements register](#appendix-full-requirements-register)

---

## 1. The product in one page

A web application for a **financial adviser** (Phase 1: one adviser, who is also the admin) to build, store and review a **goal-based financial plan** for each **client family** [BRD §1].

For each family the adviser captures:
- members, income, expenses, assets, liabilities and insurance;
- life goals (retirement, children's education, house, and so on).

The system then:
1. **Checks basic protection first:** emergency fund, health cover, term life cover. Shortfalls become top-priority actions [BRD FR-MND-*].
2. **Works out what each goal needs:** future cost, existing money earmarked for it, and the monthly or lump-sum investment required [BRD FR-CAL-01, FR-CAL-02].
3. **Projects the family's year-by-year cash flow** and compares the money needed with the money available [BRD FR-CAL-04, FR-CAL-05].
4. **Funds goals in priority order** (a waterfall) and computes a **funding ratio** per goal and for the family [BRD FR-CAL-06, FR-CAL-07, §6.1].
5. **Puts the family in category A, B, C or D** (achieved / on track / achievable with changes / not achievable) [BRD M11].
6. **Runs what-if scenarios** and auto-suggests the smallest set of changes that makes the plan work [BRD M12].
7. **Profiles risk** with a questionnaire, and **recommends an asset allocation** per goal and for the family [BRD M13, M14].
8. **Produces an action plan**, tracks what the client actually invests, and **re-runs the plan every 6 months**, keeping a frozen snapshot each time [BRD M15, M16].
9. Outputs a dashboard, a client list, a PDF plan report and an Excel export [BRD M18].

The system **recommends and records only**. It never places trades or buys insurance [BRD §2.3].

---

## 2. Scope by phase

| Phase | Build | Design for (don't build yet) |
|---|---|---|
| **1** | Everything in §1 for one adviser/admin. Resident and NRI clients (residency, foreign income and assets, currency recorded). Tax handled through post-tax return assumptions. Screen entry plus Excel/CSV upload. Allocation at asset-class level (equity / debt / gold / others). [BRD §2.1] | Company ID and User ID on every record [FR-USR-02]. Allocation and scheme selection as separate services [FR-KAI-01]. Pluggable protection methods [FR-MND-07]. Somewhere to store plan notes and references [FR-KAI-02]. |
| **2** | Mutual fund and NPS scheme data and scheme selection [M14A]; automated market-assumption feed with admin approval [FR-ASM-08]; several users per company with roles and approval workflow [FR-USR-03]; richer and AI-based protection methods [FR-MND-09, FR-MND-10]; AI knowledge-assistant integration [M20]; drawdown calculators [FR-CAL-09]; most NFRs (security, privacy, audit, performance, availability) [§8] | |
| **3** | Multi-company SaaS [FR-USR-04, FR-USR-05]; slab-based tax engine (old/new regime, capital gains, NRI TDS/DTAA); client self-service login; import from MF CAS statements and RBI Account Aggregator [FR-DAT-06]; comparison of snapshots over time [FR-REV-05]; regulatory news on the home page [FR-KAI-09, FR-KAI-10] | |
| **Never** | Placing transactions; collecting payments (possibly Phase 3); native mobile apps (but the web app must be responsive) [§2.3] | |

---

## 3. Users, roles and tenancy

| Role | Phase | What they do [BRD §3] |
|---|---|---|
| Advisor / Planner | 1 | Creates clients, enters/uploads data, runs plans and scenarios, reports, reviews |
| Administrator | 1 (same person as adviser) | Maintains assumptions, rules, questionnaire, templates, master lists |
| Client (family) | 1, offline | Provides data, receives the PDF. **No login** in Phases 1–2. |
| Company Admin | 2 | Users, roles, client assignment, company settings |
| Reviewer / Supervisor | 2 | Optional approval of plans before they go to clients |
| Knowledge Assistant | 2 | External system called through an API |
| Platform Super-Admin | 3 | Onboards companies, subscriptions, global assumptions, data feeds |
| Client (self-service) | 3 | Logs in to view the plan, update data, track progress |

**Tenancy in Phase 1:** one company, one user. But **every record carries Company ID and owner User ID from day one**, so that multi-user and multi-company come "without rework" [FR-USR-02].

[Inference] Consequences:
- Data access must always be scoped by company, even when there's only one.
- Assumption sets need a scope (platform default → company override → client override), because Phase 3 adds "assumption overrides on top of platform defaults" [FR-USR-04].
- Client ownership must be transferable between advisers (Phase 2: "client assignment/transfer" [FR-USR-03]).

Phase 1 login: a single secure login with a password policy. 2FA is listed for Phase 2 [FR-USR-01] (but see [§14](#14-problems-found-in-the-brd)).

---

## 4. Domain primer

Concepts you need to model correctly. The Freefincal knowledge base explains the maths.

| Concept | Meaning | Modelling note |
|---|---|---|
| **Family / client** | The unit of planning. One plan per family. | Members belong to a family; goals and most data hang off the family, some off a member. |
| **Earning member / dependant** | Flags on a member [FR-PRF-02] | Drive income, term cover (per earning member) and the dependants' needs inside term cover |
| **Residency** | Resident / NRI / OCI / RNOR, per **member** [FR-PRF-04] | Plus country and income currency. Amounts are shown and stored in INR using an admin exchange rate [FR-PRF-04, FR-DAT-05]. |
| **Inflation** | Prices rise each year | Several types: general (pre-retirement), during retirement, education, medical, custom [FR-ASM-01]. Each expense and goal picks one. |
| **Future cost** | Cost today × (1 + inflation)^years | [BRD §6.2] |
| **Post-tax return** | Expected yearly growth after tax, per asset class or instrument | Phase 1 has no tax engine; tax lives inside these numbers [BRD §2.1, §11] |
| **Asset class** | equity / debt / gold / real estate / cash / others | Every asset **type** maps to a class [FR-AST-02]. Allocation works on equity / debt / gold / others [FR-AAL-01]. [FF] uses only equity and fixed income. |
| **Liquidity** | liquid / semi-liquid / illiquid | Only liquid assets earmarked for emergencies count towards the emergency fund [FR-MND-01] |
| **Investable vs non-investable asset** | A self-occupied house or personal vehicle can't fund goals | Excluded from goal funding but included in net worth [FR-AST-04] |
| **Earmarking** | Reserving an asset, or part of it (% or amount), for one goal or for the emergency fund | Unearmarked investable assets form a **general pool** [FR-AST-03]. An earmarked asset counts only towards its goal [§6.2]. |
| **Corpus** | The total money needed for a goal on its date | "Net corpus" = future cost − future value of money already earmarked [FR-CAL-01] |
| **SIP / step-up** | Monthly investment, raised by a % each year | Goal maths returns "monthly investment needed with annual step-up" **or** "lump sum needed today" [FR-CAL-01] |
| **Glide path** | Equity share falling towards debt as a goal approaches | Drives each year's expected return [FR-CAL-03] and is shown as the allocation schedule [FR-AAL-03] |
| **Waterfall** | Order in which surplus is spent | High-cost debt → emergency fund → insurance gaps → goals by priority → leftover to wealth creation [§6.1] |
| **Funding ratio** | (FV of earmarked assets + FV of planned contributions) ÷ future goal cost | Family figure is weighted by the present value of goal costs [FR-CAL-06] |
| **Category A/B/C/D** | Achieved / on course / achievable with tweaks / not achievable | Based on funding-ratio bands and on whether a scenario within lever limits can fix it [M11] |
| **Lever** | A change tested in a scenario (delay a goal, save more, sell an asset …) | [FR-SCN-02 … FR-SCN-05] |
| **Goal priority / tag** | Default order by goal type; tag Essential / Important / Aspirational | Reorder allowed, and changes are recorded [FR-GOL-05] |
| **Risk category** | Conservative … Aggressive (5 levels) from a scored questionnaire | Calculated and final (adviser override with reason) are both stored [FR-RSK-02, FR-RSK-03] |
| **Emergency fund / health cover / term cover** | The three mandatory protection checks | Each computed by a pluggable, versioned **method** [FR-MND-07] |
| **Super top-up** | Cheap health cover above a deductible | Recommended to close health gaps [FR-MND-02] |
| **Employer group cover** | Health or life cover that ends with the job | Credited only partly (admin %) [FR-INS-02] |
| **Snapshot** | A frozen, read-only copy of a completed review | Inputs, assumption version, outputs, category, report [FR-REV-03] |
| **Lakh / crore** | 1 lakh = 100,000; 1 crore = 100 lakh | Accepted in entry and display [FR-DAT-05] |

---

## 5. Requirements that shape the architecture

These Phase 1 requirements decide the structure. Get them wrong and you redesign later.

| # | Requirement | Source | Design consequence [Inference] |
|---|---|---|---|
| 1 | Company ID and User ID on every record | FR-USR-02 | Tenant and owner columns everywhere; queries always scoped |
| 2 | Central, **versioned** assumptions; each plan records the version it used; re-run on latest **or original** | FR-ASM-06, §5.8 | Assumption sets are immutable once used. Edits create a new version (effective date, changed-by, reason). |
| 3 | Per-client override of **any** assumption, shown in the report | FR-ASM-07 | Effective assumptions = version + override layer, resolved before calculation |
| 4 | Protection checks run by named, versioned, swappable **methods** with a standard input and output; the plan records which method and version produced each result | FR-MND-07, FR-MND-08 | Strategy interface and method registry. Admin picks the active method. Method output = required amount, shortfall, explanation text. |
| 5 | Plan → several named **scenarios**, each changing levers; compare up to 3; exactly one **Agreed Plan** drives allocation, deployment and the report | FR-SCN-01, FR-SCN-08 | Scenario = base inputs + list of lever changes. Agreed flag is unique per plan. |
| 6 | Mandatory protection actions can't be removed in any scenario | FR-SCN-07 | Invariant enforced by the scenario layer |
| 7 | Completed review = read-only dated snapshot of inputs, assumption version, outputs, category and report; any snapshot can be viewed or downloaded | FR-REV-03, FR-REV-04 | Snapshots are immutable and self-contained. They must not reference mutable rows. |
| 8 | Review starts by **copying** the latest plan | FR-REV-02 | Plans are copyable aggregates |
| 9 | Earmark an asset, in full or in part (% or amount), for a goal or the emergency fund | FR-AST-03 | Many-to-many allocation between assets and goals, with a constraint that earmarks never exceed 100% of an asset |
| 10 | EMIs and premiums come from Liabilities and Insurance, **never entered twice** | FR-EXP-03 | Expenses in the cash flow are partly derived: user expenses + loan EMIs + policy premiums |
| 11 | Premiums for **accepted** new cover are added to projected expenses | FR-MND-06 | Recommendations have an accepted state that feeds back into the inputs |
| 12 | Recorded actual investments update the client's asset records | FR-DEP-04 (S) | Deployment writes back to Assets |
| 13 | Allocation and scheme selection are **separate services with clear inputs and outputs**, so an external assistant can be called there later | FR-KAI-01 | Allocation is its own module behind an interface, not buried in the engine |
| 14 | Somewhere in the data model for notes, references and decisions linked to a plan, with source and date | FR-KAI-02 (S) | A PlanNote entity (type, text, source, date) |
| 15 | Calculation engine separate from the UI (service/API), covered by automated tests including Freefincal-matched examples | NFR-08 | A pure engine with no UI or database dependency. The reference module is the oracle for the tests. |
| 16 | **All** rates, bands, rules, grids, questionnaires and master lists editable by admin without code changes | NFR-09 | Rules are data: categories, goal types, priority order, bands, grids, questionnaire, health tables, lever limits … |
| 17 | Overrides need a reason, and both values are kept: risk category, allocation, protection method (Phase 2) | FR-RSK-03, FR-AAL-06, FR-MND-10 | A reusable "calculated value + override + reason + who/when" pattern |
| 18 | Category history across reviews (e.g. C → B) | FR-CAT-04 | Store category per plan run and snapshot |
| 19 | Consent recorded with date and version of the consent text | FR-PRF-06 | Versioned consent texts; consent records point to a version |
| 20 | Amounts stored in INR; Indian number formats | FR-DAT-05, FR-PRF-04 | Store INR. Also keep the original currency and amount for NRI items ([§13](#13-open-decisions), decision S9). |

---

## 6. Domain model

### 6.1 Entities

Fields marked **[BRD]** are listed in BRD §7 or §5. The BRD says a full data dictionary will be prepared at design stage [§7].

| Entity | Key fields | Source |
|---|---|---|
| **Company** | id, name, branding (logo), registration no. | [BRD §7, FR-OUT-03] |
| **User** | id, company, role, status | [BRD §7] |
| **Client (Family)** | id, company, advisor (owner), primary contact, PAN (optional), city, city tier (metro / tier-1 / tier-2 / other), consent, status (active / archived), review frequency, next review date, notes, attachments | [FR-PRF-01, FR-PRF-03, FR-PRF-06, FR-PRF-07, FR-REV-01, §7] |
| **FamilyMember** | id, client, name, relation (self / spouse / child / parent / other), DOB (age derived), gender, dependant Y/N, earning Y/N, occupation (salaried / self-employed / business / professional / retired / homemaker / student), health notes, residency (Resident / NRI / OCI / RNOR), country, income currency, retirement age (earners), life expectancy (default from assumptions) | [FR-PRF-02, FR-PRF-04, FR-PRF-05] |
| **Consent** | client, date, consent-text version | [FR-PRF-06] |
| **IncomeItem** | member, source (salary take-home / employer PF-NPS / bonus / business / rental / interest-dividend / pension / foreign / other), amount, frequency (monthly / quarterly / annual / one-time), currency, growth % (default by occupation), start year, end year | [FR-INC-01, FR-INC-02] |
| **PostRetirementIncome** | stream (pension / rent / annuity), start and stop year in retirement, growth | [FR-INC-03] (may be an IncomeItem subtype [Inference]) |
| **OneTimeInflow** | type (gratuity, maturity, inheritance, asset sale), year, amount, optional goal link, "uncertain" flag when used as a lever | [FR-INC-04, FR-SCN-05] |
| **ExpenseItem** | category (admin list), amount, frequency (monthly / annual), Essential / Discretionary, continues in retirement Y/N, inflation type (general / education / medical / custom) | [FR-EXP-01, FR-EXP-02]. Quick-entry alternative: one monthly total + annual expenses [FR-EXP-05] |
| **Asset** | owner member, type (about 20 types: bank, FD/RD, debt/equity/hybrid MF, direct equity, EPF, VPF, PPF, NPS Tier I/II with equity share, SSY, NSC/SCSS/KVP, bonds, gold physical/SGB/ETF, real estate self-occupied/investment, ULIP/endowment surrender value, ESOPs, foreign, other), asset class (mapped from type), current value, valuation date, ongoing contribution (monthly/annual), lock-in/maturity date, liquidity, investable Y/N | [FR-AST-01, FR-AST-02, FR-AST-04] |
| **Earmark** | asset, target (goal **or** emergency fund), share as % **or** amount | [FR-AST-03] |
| **Liability** | type (home / vehicle / personal / education / gold / credit card / business / other), lender, borrower member, outstanding principal, rate, EMI, remaining tenure, start date, tax benefit Y/N. Derived: high-cost flag when the rate is above the admin threshold, which makes repayment a priority action before goal investing. | [FR-LIA-01, FR-LIA-03, §7] |
| **InsurancePolicy** | type (term / endowment-money-back / ULIP / whole life / health individual-floater / top-up / super top-up / critical illness / personal accident / employer group), insurer, insured members (many), sum assured, annual premium, policy term, premium-paying term, maturity value and year, employer-provided flag ("ends with employment"). Endowment, ULIP and money-back maturity values feed assets or inflows, and low-return insurance-investment policies get an advisory "review this policy" note. | [FR-INS-01, FR-INS-02, FR-INS-03] |
| **Goal** | type (Retirement / Child education UG-PG / Child marriage / House / Vehicle / Travel / Business start-up / Parents' care / Wealth-legacy / Custom), name, beneficiary member, present cost, target year (or beneficiary's age), year investing starts, inflation, flexible Y/N with max delay years, priority, tag (Essential / Important / Aspirational) | [FR-GOL-01, FR-GOL-02, FR-GOL-05] |
| — Recurring goal | first year, every N years, number of times, present cost, inflation | [FR-GOL-03] |
| — Retirement goal | expenses continuing in retirement, retirement age, life expectancy (younger spouse), inflation before/during retirement, post-retirement income, lump sums at retirement | [FR-GOL-04] |
| **AssumptionSet** (versioned) | version, effective date, scope, inflation table, returns table (pre- and post-tax, about 15 instruments, plus annuity rate), income-growth defaults by occupation, step-up default, rule parameters (emergency months, term-cover parameters, health base table by city tier and family size, category bands, high-cost debt threshold, review frequency, EMI/debt warning limits, employer-cover credit %), allocation grid and glide paths, risk questionnaire and bands, created by, reason | [FR-ASM-01 … FR-ASM-06, §7] |
| **AssumptionOverride** | client, assumption key, value, reason | [FR-ASM-07] |
| **ProtectionMethod** (config) | kind (emergency / health / term), name, version, parameters, active flag | [FR-MND-07] |
| **RiskQuestionnaire** (versioned) | questions, options, scores, bands → category | [FR-RSK-01, FR-RSK-02] |
| **RiskProfile** | client, questionnaire version, responses, score, calculated category, final category, override reason, date | [FR-RSK-03, FR-RSK-04, §7] |
| **Plan** | id, client, assumption version, status, agreed scenario | [§7] |
| **Scenario** | plan, name, base or derived, lever changes, outputs (funding ratios, category, allocation), agreed flag | [FR-SCN-01, FR-SCN-08, §7] |
| **PlanResult** [Inference] | the engine's output for one scenario run: cash-flow table, protection results with method versions, per-goal maths and funding ratios, category with reasons, allocation, run time | [FR-CAT-01, FR-MND-07, NFR-08] |
| **PlanNote** | plan, type (market view, regulatory note …), text, source, date | [FR-KAI-02] |
| **Action** | plan, type (build emergency fund / buy term / buy health / start SIP / lump sum / prepay loan …), goal, asset class, recommended amount, target date | [FR-DEP-01] |
| **Deployment** | action, date, instrument/scheme, actual amount, mode (SIP / lump sum), status (Pending / Done / Partly done / Dropped), remarks | [FR-DEP-02] |
| **ReviewSnapshot** | client, date, frozen inputs and outputs, assumption version, category, report file | [FR-REV-03, §7] |
| **LifeEvent** | client, type (marriage, birth, job change, inheritance, illness), date. Triggers an off-cycle review. | [FR-REV-06] |
| **ImportBatch** [Inference] | file, mode (new client / update: replace section or add rows), row-level errors, preview, confirmed | [FR-DAT-03, FR-DAT-04] |
| **MasterLists** | expense categories, goal types with default inflation and priority order, asset types → class mapping, city tiers, exchange rates | [FR-EXP-01, FR-GOL-01, FR-GOL-05, FR-PRF-04] |
| **ChangeLog / Audit** | who, when, entity, old value, new value | Phase 1 needs: priority changes [FR-GOL-05], assumption changes [FR-ASM-06], overrides. Full audit is NFR-03 (Phase 2). |
| **SchemeMaster** (Phase 2) | scheme code, AMC, category, NAV history, AUM, TER, manager, metrics, rank, data date | [§7, FR-SCH-01] |

### 6.2 Relationships

```
Company 1─* User
Company 1─* Client ── owner ──► User
Client 1─* FamilyMember        Client 1─* Goal          Client 1─* Plan ─* Scenario (one agreed)
FamilyMember 1─* IncomeItem    Client 1─* ExpenseItem   Plan 1─* Action 1─* Deployment
FamilyMember 1─* Asset ─* Earmark ─► Goal | EmergencyFund
FamilyMember 1─* Liability     InsurancePolicy *─* FamilyMember (insured)
Client 1─* RiskProfile ─► RiskQuestionnaire(version)
Plan ─► AssumptionSet(version)  + Client 1─* AssumptionOverride
Client 1─* ReviewSnapshot (immutable)   Client 1─* LifeEvent   Plan 1─* PlanNote
```

### 6.3 Invariants

| Invariant | Source |
|---|---|
| Earmarks on one asset never total more than 100% of its value | [Inference from FR-AST-03] |
| An earmarked asset counts only towards its own goal | [BRD §6.2] |
| Non-investable assets are excluded from goal funding but included in net worth | [FR-AST-04] |
| EMIs and premiums exist only on Liabilities and Policies, never as ExpenseItems | [FR-EXP-03] |
| At most one agreed scenario per plan | [FR-SCN-08] |
| Mandatory protection actions are present in every scenario | [FR-SCN-07] |
| Snapshots and used assumption versions are never modified | [FR-REV-03, FR-ASM-06] |
| Every plan run records its assumption version and its protection method versions | [FR-ASM-06, FR-MND-07] |
| An override always has a reason; the calculated value is kept alongside | [FR-RSK-03, FR-AAL-06] |
| Delete needs confirmation; archive is the normal path | [FR-PRF-01] |
| A flexible goal can only be delayed up to its maximum delay | [FR-GOL-02, FR-SCN-02] |
| Investing can't start on or after the goal year | [FF macro check, Inference] |

### 6.4 Module boundaries (proposal) [Inference]

A starting point, grouped by the BRD's modules. Not a mandated design.

| Module | Owns | BRD modules |
|---|---|---|
| Identity and tenancy | Company, User, roles, login | M19 |
| Client profile | Client, FamilyMember, Consent, notes, attachments, LifeEvent | M1 |
| Financial data | IncomeItem, ExpenseItem, Asset, Earmark, Liability, InsurancePolicy, OneTimeInflow | M2–M6 |
| Goals | Goal (one-time, recurring, retirement), priorities | M7 |
| Configuration | AssumptionSet versions, overrides, master lists, grids, questionnaire, method selection | M8, part of M13 |
| **Calculation engine** (pure, no storage) | Projection, protection methods, goal maths, waterfall, funding ratio, categorisation | M9–M11 |
| Scenario planning | Plan, Scenario, levers, auto-suggest, agreed plan, PlanResult | M12 |
| Risk profiling | RiskProfile | M13 |
| **Allocation service** (separate, per FR-KAI-01) | Goal and family allocation, glide path, rebalancing | M14 |
| Scheme selection service (Phase 2) | SchemeMaster, screening, suggestions | M14A |
| Actions and deployment | Action, Deployment | M15 |
| Reviews | Review workflow, ReviewSnapshot, reminders | M16 |
| Import/export | Templates, ImportBatch, Excel export | M17, FR-OUT-05 |
| Reporting | Dashboard, client list, PDF, charts | M18 |
| Integration ports (Phase 2+) | Market data feed, MF/NPS data, knowledge assistant, external protection models | M8, M14A, M20 |

Interfaces the BRD itself requires:
- a **protection method** interface with standard input and output [FR-MND-08];
- **allocation** and **scheme-selection** services with clear inputs and outputs [FR-KAI-01];
- a **knowledge-assistant** port with authentication, timeouts and a fallback so the plan still works without it [FR-KAI-08];
- external services pluggable "through defined interfaces" [NFR-10].

---

## 7. Lifecycles

### 7.1 Planning journey [BRD §4]

1. **Onboard:** create the family, record consent and residency.
2. **Capture data:** on screen (wizard with save-as-draft and a progress indicator) or by template upload.
3. **Validate:** required fields, consistency (e.g. EMI vs income), missing information flagged.
4. **Mandatory checks:** emergency fund, health, term. Shortfalls become the first actions.
5. **Goal planning:** inflate costs, project existing investments, compute SIP or lump sum per goal.
6. **Gap analysis and category:** required vs available surplus, funding ratios, A/B/C/D.
7. **What-if:** for C and D, run scenarios with levers; agree the final goal set and priorities.
8. **Risk profiling:** questionnaire score, adviser override with reason.
9. **Asset allocation:** per goal and for the family, by category, time to goal, age and risk profile.
10. **Recommendation and report:** action plan, investment schedule, PDF.
11. **Deployment tracking:** record actual investments.
12. **Periodic review:** half-yearly by default. Update, re-run, save a new dated snapshot.

### 7.2 States [Inference, from the BRD's steps]

| Object | States and transitions |
|---|---|
| Client | Draft (data incomplete) → Active → Archived. Delete with confirmation. |
| Plan | Draft inputs → Computed (results go stale when inputs or assumptions change) → Scenarios explored → **Agreed** (one scenario marked) → Actions generated → in tracking → Review started (a copy of the latest plan) → **Snapshot** (read-only). Phase 2 inserts an optional *Submitted → Approved* step before the plan goes to the client [FR-USR-03]. |
| Recommendation (e.g. new term cover) | Recommended → Accepted (premium now in projections [FR-MND-06]) → Action → Done / Partly done / Dropped |
| Action | Pending → Done / Partly done / Dropped; flagged when past its target date [FR-DEP-02, FR-DEP-03] |
| AssumptionSet | Draft → Active (effective date) → Superseded. Never edited once used. |
| RiskProfile | Taken → (overridden) → re-profile prompted at review or after a life event [FR-RSK-04] |
| Review | Due (calculated from frequency) → Overdue → In progress → Completed (snapshot). Life events trigger off-cycle reviews [FR-REV-01, FR-REV-06]. |
| Import | Uploaded → Validated (row/field errors) → Corrected → Previewed → Confirmed and saved [FR-DAT-03] |

---

## 8. The calculation engine

### 8.1 Pipeline

A plan run, in order. Steps 1–8 are in BRD §4 and §6. The ordering of 8–10 is the subject of decision S7 in [§13](#13-open-decisions).

| # | Stage | Inputs | Outputs | Rules |
|---|---|---|---|---|
| 1 | Resolve assumptions | Assumption version + client overrides + active method versions | Effective parameter set | FR-ASM-06, FR-ASM-07 |
| 2 | Build timeline | Members' ages, retirement ages, life expectancy | Years from now to horizon | Horizon not defined in the BRD ([§13](#13-open-decisions), S4). [FF] runs to the younger spouse's age 90. |
| 3 | Project income | IncomeItems, growth, start/end years, frequency, currency → INR; post-retirement streams; one-time inflows | Income per year (by member and source) | FR-INC-02 … FR-INC-05 |
| 4 | Project outflows | Expenses × their inflation type, "continues in retirement"; EMIs from loan amortisation (stop at closure); premiums (existing + accepted new) | Outflow per year | FR-EXP-02, FR-EXP-03, FR-LIA-02, FR-MND-06 |
| 5 | Cash flow | 3 − 4 − goal withdrawals | **Investable surplus per year** | FR-CAL-04; §6.2 "Investable surplus = Income − (expenses + EMIs + premiums)" |
| 6 | Protection checks (methods) | Standard input set: family, income, expenses, liabilities, assets, existing cover, city tier, health notes | Required amount, shortfall, explanation, status (Adequate / Partial / Missing) per check | FR-MND-01 … FR-MND-08 |
| 7 | Goal maths | Each goal + earmarked assets + glide-path returns | Future cost, FV of earmarked assets, net corpus, required SIP (with step-up) and lump sum | FR-CAL-01, FR-CAL-02, FR-CAL-03 |
| 8 | Waterfall | Surplus by year, protection shortfalls, high-cost debt, goals by priority | Money allocated to each item; goal status Funded / Partly / Not funded | §6.1, FR-CAL-05, FR-CAL-07 |
| 9 | Funding ratios | 7 + 8 | Per goal; family ratio weighted by PV of goal costs | FR-CAL-06 |
| 10 | Category | Ratios, surplus vs required, scenario search | A / B / C / D with main reasons ("Retirement 62% funded") | M11 |
| 11 | Allocation (separate service) | Goals, time to goal, final risk category, age, funding category | Per-goal and family target allocation, glide path, rebalancing, split of new money | M14 |

Scenarios re-run stages 1–11 with levers applied. Auto-suggest searches over levers ([§8.6](#86-scenarios-and-auto-suggest-m12)).

### 8.2 Conventions to fix before coding

| Topic | What we know |
|---|---|
| Time step | Not stated in the BRD. [FF] uses an annual step with the year's SIP invested at the start of the year. The choice changes results: the BRD's §6.3 example gives ₹11,012 under [FF]'s convention, about ₹11,478 with monthly compounding, and the BRD says about ₹11,300 ([§13](#13-open-decisions), S3). |
| Money | Stored in INR [FR-DAT-05]. [Inference] Store money as exact decimals; compute projections in floating point; round only for display. Rounding rules matter for matching [FF] (Excel `ROUND` rounds halves up). |
| Display | ₹ symbol, lakh/crore formatting [FR-DAT-05, NFR-06] |
| Returns | Post-tax assumptions per asset class or instrument [FR-ASM-02] |
| Solving | "Required SIP" has no closed form once the glide path varies returns. Use a numeric root-finder (bisection converges reliably). [FF] uses Excel Goal Seek. |
| Determinism | Same inputs + assumption version + method versions ⇒ same outputs (required for re-run-on-original [FR-ASM-06] and snapshots) [Inference] |

### 8.3 Protection checks (M9)

The BRD defines the default Phase 1 methods in words. There is **no reference implementation** (Freefincal has none of this).

| Check | Default method [BRD] | Parameters (admin) |
|---|---|---|
| Emergency fund [FR-MND-01] | Required = N months × (essential monthly expenses + EMIs + annual premiums ÷ 12). Available = liquid assets earmarked for emergencies. Show the shortfall and a build-up plan (e.g. over 6–12 months). | N (default 6; e.g. 9–12 for self-employed or single-income families) |
| Health [FR-MND-02] | Recommended family cover = base amount (by city tier and family size) + extra for senior parents. Compare with personal cover; employer cover only partly credited. Recommend base + super top-up. | Base table, senior add-on, employer credit % [FR-INS-02] |
| Term, per earning member [FR-MND-03] | Need = outstanding liabilities + PV of dependants' future goals + PV of family expenses until the youngest dependant is independent (or over the spouse's life expectancy), net of the spouse's income − (investable assets + existing life cover). Show an income multiple (10–15×) for comparison. | Method parameters, multiple range |
| PA / critical illness [FR-MND-04] | Advisory flag if missing | |
| Status [FR-MND-05] | Adequate / Partial / Missing per check | Thresholds for "Partial" are not defined ([§13](#13-open-decisions), C list) |

Method contract [FR-MND-08]: **standard input** (family profile, income, expenses, liabilities, assets, existing cover, city tier, health notes) → **standard output** (required amount, shortfall, explanation text). Phase 2 adds richer rule sets and statistical/AI models, with side-by-side comparison and adviser override with a reason [FR-MND-09, FR-MND-10].

### 8.4 Goal funding (M10)

Reference maths exists. See [knowledge base §7–§9](Freefincal_Knowledge_Base.md#9-step-4a-one-time-goals-) and the [reference module](../reference/freefincal/freefincal_ref.py).

| Item | BRD rule [§6.2] | [FF] reference |
|---|---|---|
| Future goal cost | Present cost × (1 + goal inflation)^years | Same |
| FV of existing assets | Current value × (1 + post-tax return of its class)^years; earmarked counted only for its goal | Same, but [FF] grows them over the investing years only (a quirk; don't copy) |
| Monthly investment | The SIP that, stepping up yearly and earning the glide-path return, builds the net corpus by the goal date | Annual step, start-of-year contribution, Goal Seek |
| Lump sum | Net corpus ÷ (1 + glide-path return)^years | Compounded year by year along the glide path; invested when investing starts |
| Retirement corpus | PV at retirement of inflation-adjusted net expenses (expenses − post-retirement income) over the retirement period, at the post-retirement return and inflation [FR-CAL-02] | **Different method:** a 4-bucket portfolio ([§13](#13-open-decisions), S2) |
| Glide path | The goal's yearly return follows its planned allocation, moving from equity to debt as the goal nears [FR-CAL-03] | 3-segment rule (hold, then two linear glides) |
| Recurring goals | Every N years, number of times [FR-GOL-03] | Closed-form growing annuity per occurrence |
| Portfolio view | Independent portfolio per goal (default), or unified (S) [FR-CAL-08] | Both exist; the unified one has bugs |
| Drawdown aids | Phase 2 (C) [FR-CAL-09] | Buckets, income flooring, annuity ladder |

### 8.5 Categorisation (M11)

Bands are admin-configurable; the BRD gives starting defaults. **No reference implementation.**

| Category | Definition | Default rule [BRD M11] |
|---|---|---|
| A: Achieved | Current assets alone fund all Essential and Important goals | Funding ratio from current assets only ≥ 100% |
| B: On course | Funded by current assets plus current savings, without changes | Funding ratio with current savings ≥ 100% **and** surplus ≥ required investment |
| C: Achievable with tweaks | Shortfall closable with reasonable levers | Funding ratio 70% to < 100%, **or** a scenario within lever limits reaches ≥ 100% |
| D: Not achievable | Not fixable within lever limits | Funding ratio < 70% **and** no scenario within limits reaches 100% |

- Assigned automatically after each run, with the main reasons [FR-CAT-01].
- Goal-level status Funded / Partly funded / Not funded is shown alongside [FR-CAT-02].
- Aspirational goals are reported but don't lower the category (configurable) [FR-CAT-03].
- History is kept [FR-CAT-04].

[Inference] The C/D boundary **depends on the scenario search**, so categorisation calls the auto-suggest engine. Design for that dependency.

### 8.6 Scenarios and auto-suggest (M12)

**Levers:**

| Group | Levers |
|---|---|
| Goals [FR-SCN-02] | Delay (within max delay for flexible goals), reduce target, change inflation, drop or merge Aspirational goals, change priority order |
| Income and savings [FR-SCN-03] | Raise monthly investment, raise step-up %, cut discretionary expenses by % or amount, add income, spouse returns to work |
| Assets and loans [FR-SCN-04] | Reallocate idle or low-yield assets, sell non-core assets, prepay or restructure loans, delay retirement |
| External help [FR-SCN-05] | Family support, education loan, employer benefits, expected inheritance. Each is marked an **uncertain inflow**. |

**Rules:**
- Compare up to 3 scenarios side by side on funding ratio, category, monthly investment and goal status [FR-SCN-01].
- Protection actions can't be removed [FR-SCN-07].
- One scenario becomes the Agreed Plan [FR-SCN-08].

**Auto-suggest** [FR-SCN-06]: propose the **smallest set of changes**, in the admin-defined order of least disruption, that moves the family to category B. Phrase them as if-then statements, e.g. "If you increase SIP by ₹8,000/month and delay the house goal by 2 years, all essential goals are funded". The search algorithm and the lever limits are not defined ([§13](#13-open-decisions), S6; BRD §12 question 5). It must still fit the 3-second budget [NFR-04].

### 8.7 Risk profiling (M13)

- Admin-maintained questionnaire covering **risk capacity** (age, income stability, dependants, liabilities, emergency fund, horizon) and **risk tolerance** (attitude, reaction to losses, experience) [FR-RSK-01].
- Score → one of 5 categories [FR-RSK-02].
- Override with a mandatory reason; both categories are stored and shown [FR-RSK-03].
- Dated responses are kept for suitability records; re-profiling is prompted at review or after a life event [FR-RSK-04].
- Questionnaire content and scoring are open (BRD §12 question 2).

### 8.8 Asset allocation (M14)

| Rule | Source |
|---|---|
| Per goal: admin grid of (time to goal × final risk category) → equity / debt / gold / others %. Goals ≤ 3 years (configurable) mostly debt/liquid. | FR-AAL-01 |
| Adjust for age (equity cap falls with age) and funding category. A: may lower risk to protect the corpus. D: no extra risk to chase returns; close the gap through goal changes instead. | FR-AAL-02 |
| Year-by-year glide path from equity to debt per goal | FR-AAL-03 |
| Combine into a family target; compare with current allocation; rebalancing amounts by asset class | FR-AAL-04 |
| Split new SIPs and lump sums by goal and asset class, down to sub-asset (large-cap / flexi-cap / mid-small; short-duration / liquid / PPF / EPF / NPS) | FR-AAL-05 (S) |
| Adviser adjustment within admin limits, with reason | FR-AAL-06 |

[FF] gives only the glide-path segment rule and a 2-class split. The grid values and age caps are open (BRD §12 question 3).

---

## 9. Configuration and assumptions

Admin-maintained, versioned, editable without code [FR-ASM-*, NFR-09]:

| Group | Items |
|---|---|
| Inflation | General (pre-retirement), during retirement, education, medical, custom |
| Returns (pre- and post-tax) | Large-cap, mid/small-cap, hybrid, debt funds, FD, PPF, EPF, NPS (by equity mix), SCSS, gold, real estate, savings bank, liquid funds, international equity; annuity rate |
| Growth | Income growth by occupation; default SIP step-up % |
| Protection rules | Emergency months; term-cover parameters; health base amounts by city tier and family size; employer-cover credit %; active method per check |
| Categorisation | Funding-ratio bands; whether Aspirational goals count |
| Debt | High-cost debt threshold; EMI-to-income and debt-to-asset warning limits |
| Allocation | Grid (time to goal × risk category), glide paths, age caps, short-term threshold, adviser adjustment limits |
| Scenarios | Lever order of least disruption; lever limits |
| Risk | Questionnaire, scores, bands |
| Reviews | Default frequency (half-yearly) |
| Master lists | Expense categories, goal types with default inflation and priority order, asset types → class, city tiers, exchange rates |
| Templates | Upload template, report sections, consent text |

[FF]'s values ([knowledge base §4](Freefincal_Knowledge_Base.md#4-assumptions-and-hard-coded-constants)) are examples only. The business signs off the defaults [BRD §11, dependency].

---

## 10. Data in, data out

**In:**

| Channel | Requirements |
|---|---|
| Wizard | Step-by-step screens, save as draft, progress indicator, inline validation [FR-DAT-01] |
| Template | Downloadable Excel/CSV, one sheet per section (Family, Income, Expenses, Assets, Liabilities, Insurance, Goals), with instructions and drop-downs [FR-DAT-02] |
| Upload | Validate format and values, error report by row and field, corrections, **preview and confirm before saving** [FR-DAT-03] |
| Upload modes | Create a new client, or update an existing one (replace a section / add rows) [FR-DAT-04] |
| Phase 3 | MF CAS statements, RBI Account Aggregator [FR-DAT-06] |

**Out:**

| Output | Contents |
|---|---|
| Client dashboard [FR-OUT-01] | Net worth, cash-flow summary, protection status, goals with funding ratio and status, family category, risk category, current vs target allocation, pending actions, next review date |
| Adviser home / client list [FR-OUT-02] | All clients with category, risk category, net worth, last review, next review due, overdue actions; filter, sort, search |
| PDF report [FR-OUT-03] | Cover, executive summary, family profile, net worth statement, cash flow, protection analysis, goal-wise plans, category and what-if recommendations, risk profile, asset allocation, action plan, **assumptions used**, disclaimers. Adviser branding (logo, name, registration no.). Within 15 s [NFR-04]. Section selection and commentary boxes (S) [FR-OUT-06]. |
| Charts [FR-OUT-04] | Net worth projection, goal funding bars, surplus by year, allocation pie (current vs target), corpus glide path |
| Excel export [FR-OUT-05] | All inputs, assumptions and calculated projection tables for a plan or snapshot |
| Indicative screens [BRD §10] | 16 screens, from login to the knowledge-assistant panel |

Derived figures shown on screens: household income by member and source [FR-INC-05]; expense totals, essential/discretionary split and savings ratio [FR-EXP-04]; net worth and current allocation [FR-AST-05]; debt ratios [FR-LIA-04]; FV of linked assets at goal date [FR-GOL-06]; recommended vs actual, overdue actions [FR-DEP-03]; upcoming and overdue reviews [FR-REV-01].

---

## 11. Non-functional requirements and their design impact

| ID | Requirement | Phase | Design impact [Inference] |
|---|---|---|---|
| NFR-01 | TLS 1.2+, encryption at rest, hashed passwords, 2FA, session timeout, role-based access ready | 2 | Build role checks in from the start; adding them later touches every endpoint |
| NFR-02 | DPDP Act 2023: consent, purpose limitation, access/correct/erase, retention, breach handling | 2 | Erasure conflicts with immutable snapshots and SEBI record retention. Plan for this. |
| NFR-03 | Audit trail: who, when, old/new value for client data, assumptions, overrides, reports | 2 | A Phase 1 change log already exists for some items (§5). Make it generic. |
| NFR-04 | Plan run and dashboard < 3 s for ≤ 10 members, ≤ 20 goals, 40 years; PDF < 15 s | 2 | The engine is small. The risk is the auto-suggest search, which multiplies runs. |
| NFR-05 | 99.5% in business hours, daily backups, point-in-time restore, **data hosted in India** | 2 | Hosting choice |
| NFR-06 | Responsive; latest Chrome/Edge/Safari/Firefox; Indian number format, ₹ | 2 | |
| NFR-07 | Scale to multiple companies and thousands of clients without redesign | **1** (S) | Tenancy (§3) |
| NFR-08 | Engine separate from UI; automated tests incl. Freefincal-matched cases | **1** | Pure engine + reference oracle |
| NFR-09 | Everything configurable by admin without code | **1** | Rules as data (§9) |
| NFR-10 | API-first, modular, external services through defined interfaces | 2 | Ports (§12) |
| NFR-11 | No personal data to external AI; responses logged with sources; adviser decides | 2 | Anonymised context object for the assistant [FR-KAI-04] |

---

## 12. Future integrations to leave room for

| Port | Phase | What the BRD says |
|---|---|---|
| Market-data feed (CPI, G-sec/FD/small-savings rates, index returns) | 2 | Admin approval before use [FR-ASM-08] |
| MF and NPS scheme data | 2 | NAV history, category, AUM, TER, manager, portfolio, benchmark; NPS fund returns by manager [FR-SCH-01]. Metrics: trailing/rolling returns, consistency, downside risk, Sharpe/Sortino [FR-SCH-02]. Screening rules [FR-SCH-03]. Suggestions per bucket with override [FR-SCH-04]. NPS choice [FR-SCH-05]. Flag weak or overlapping holdings [FR-SCH-06]. Date-stamped refresh [FR-SCH-07]. |
| Protection models (statistical/AI) | 2 | As alternative methods with explanations [FR-MND-10] |
| Knowledge assistant | 2 | Panel on allocation, scheme and scenario screens [FR-KAI-03]; anonymised client context [FR-KAI-04]; sourced answers, stale sources flagged [FR-KAI-05]; suggestions only, accepted by the adviser within limits with a reason [FR-KAI-06]; every query, answer and action logged [FR-KAI-07]; secure API with fallback [FR-KAI-08] |
| Users and roles; plan approval | 2 | FR-USR-03 |
| SaaS: tenants, branding, subscriptions, super-admin | 3 | FR-USR-04, FR-USR-05 |
| Tax engine, client login, CAS/AA import, snapshot comparison | 3 | §2.2, FR-DAT-06, FR-REV-05 |

Compliance constraints with design impact [BRD §9, marked "can be covered in Phase 2"]:
- SEBI IA regulations: risk profiling, suitability, documented rationale, **record retention** and disclosures.
- Disclaimers on every report.
- Advice vs distribution rules for scheme recommendations.
- NRI product restrictions (FEMA) noted in the report.
- AI outputs explainable and logged.
- Freefincal licence: attribution for reused logic.

---

## 13. Open decisions

### A. Structural decisions: these block class design

| # | Decision | Why it's structural | Options | Source |
|---|---|---|---|---|
| S1 | **Funding-ratio definition.** What are "planned contributions" in FR-CAL-06? The SIP the family can afford after the waterfall, or the SIP the goal requires? | Drives category, status and auto-suggest. §6.3 gives ~80%; the §6.2 formula gives ~84%. | (a) contributions allocated by the waterfall (b) the family's stated capacity for that goal | FR-CAL-06, §6.3 |
| S2 | **Retirement-corpus method** | Different maths and inputs | (a) single PV of net expenses at the post-retirement return (BRD wording) (b) [FF] bucket method (c) both, as pluggable methods like the protection checks | FR-CAL-02 vs [FF] |
| S3 | **Time convention** (annual start-of-year vs monthly) | Core of every projection; decides whether NFR-08 Freefincal-matched tests can pass | Annual (matches [FF]) / monthly / configurable | NFR-08, §6.3 |
| S4 | **Several earners, different retirement ages; planning horizon** | [FF] has one retirement for the couple. The BRD has a retirement age per earning member and one retirement goal using the younger spouse's life expectancy. | One family retirement goal with staggered income end dates; or one retirement goal per earner | FR-PRF-05, FR-GOL-04 |
| S5 | **Waterfall over time.** Is surplus allocated once (current monthly surplus) or year by year as surplus changes? | Shapes the cash-flow engine and funding status | Single-period allocation / yearly allocation / both | FR-CAL-05, FR-CAL-07, §6.1 |
| S6 | **Auto-suggest search.** Greedy in least-disruption order, or the minimal combination? What are the lever limits and step sizes? | Algorithm, performance, and the C/D boundary | Greedy ladder / bounded combinatorial search | FR-SCN-06, §12 Q5 |
| S7 | **Circular dependency between allocation and funding.** Funding uses glide-path returns (FR-CAL-03); the glide path comes from the allocation (FR-AAL-03); the allocation depends on the funding category (FR-AAL-02); the category depends on funding. | Engine stage order | (a) fund with a time-based default glide path, then adjust the allocation (one pass) (b) iterate until stable (c) category adjusts only the advice, not the returns | FR-CAL-03, FR-AAL-01, FR-AAL-02 |
| S8 | **What a scenario stores:** lever deltas on the base inputs, or a full copy of the inputs | Data model, comparison, and the agreed plan feeding actions | Deltas / copy-on-write | FR-SCN-01 |
| S9 | **NRI currency.** Store INR only (FR-DAT-05), or also the original amount and currency? | Revaluing when exchange rates change | INR only / original + INR | FR-PRF-04, FR-DAT-05 |
| S10 | **Plan vs snapshot model.** Is a review a new Plan copied from the last, with a snapshot frozen at the end? How do agreed plan, actions and deployments carry over between reviews? | Aggregate boundaries | Plan versions / single living plan + snapshots | FR-REV-02, FR-REV-03, FR-DEP-* |
| S11 | **Emergency fund and protection actions in the waterfall.** Funded from surplus, from existing assets, or both? Over what build-up period? | Cash-flow engine | Per BRD: "taken from surplus/assets before goals are funded" (mix not defined) | §5.9 intro, FR-MND-01 |
| S12 | **High-cost debt.** Advisory only, or auto-included in the waterfall (configurable)? | Waterfall stage | Config flag | §6.1 step 1, FR-LIA-03 |

### B. Configuration values: these don't block design

They go into the assumptions master, so build the structure and fill in values later.

| Item | Source |
|---|---|
| A/B/C/D band limits; whether Aspirational goals count | §12 Q1, FR-CAT-03 |
| Risk questionnaire content, scoring, category mapping | §12 Q2 |
| Allocation grid values and age caps | §12 Q3 |
| Health base table; term-cover parameters | §12 Q4 |
| Lever limits (max expense cut, max delay, max step-up) | §12 Q5 (the structure belongs to S6) |
| Which drawdown tools, and when | §12 Q6 |
| NRI currencies, product restrictions, tax notes | §12 Q7 |
| Report branding; client e-sign or acknowledgement | §12 Q8 |
| Data provider for MF/NPS and market data | §12 Q9 |
| Hosting, stack, budget, timeline | §12 Q10 |
| Advanced protection rules or models, and who validates them | §12 Q11 |
| Knowledge-assistant scope and context limits | §12 Q12 |
| Thresholds for protection status "Partial" | FR-MND-05 (not defined) |

---

## 14. Problems found in the BRD

| # | Issue | Where |
|---|---|---|
| 1 | The worked example's 80% funding ratio doesn't match the §6.2 formula (~84% when earmarked assets are counted). Its ~₹11,300 SIP matches neither convention (₹11,012 annual, ~₹11,478 monthly). | §6.3 |
| 2 | Security, privacy and audit NFRs are Phase 2, but Phase 1 already stores PAN, health notes and family finances. | NFR-01 … NFR-03 |
| 3 | 2FA is "phase 2" inside a Phase 1 requirement, and also listed in NFR-01. | FR-USR-01 |
| 4 | The retirement-corpus wording (single PV) differs from the Freefincal method the BRD says to reuse. | FR-CAL-02 vs Appendix B |
| 5 | Planning horizon, timing convention and the meaning of "planned contributions" are undefined. | §6, FR-CAL-06 |
| 6 | Compliance section is labelled "can be covered in Phase 2", yet Phase 1 includes risk profiling and suitability records that SEBI rules govern. | §9 |
| 7 | Category B's rule needs both a funding ratio and a surplus test. How those combine with goal-level status isn't specified. | M11 |

---

## 15. Where reference maths exists

| Area | Reference available | Use |
|---|---|---|
| One-time goal maths (future cost, FV of holdings, SIP, lump sum, glide path) | ✅ [FF], verified, in the reference module | Oracle for unit tests |
| Retirement corpus (buckets, income flooring), retirement SIP | ✅ [FF], verified | Oracle; or one method option under S2 |
| Recurring goals, unified portfolio, cash-flow layout, affordability test | 📖 [FF], read from formulas | Design reference |
| Annuity ladder | ✅ [FF], verified | Phase 2 drawdown (FR-CAL-09) |
| Protection checks (M9) | BRD words only | Write our own test cases |
| Loan amortisation (FR-LIA-02) | Standard formula, none in the docs | |
| Funding ratio, waterfall, category (M10 parts, M11) | BRD words only (with the §6.3 inconsistency) | Needs S1, S5 decided |
| Scenarios and auto-suggest (M12) | BRD words only | Needs S6 decided |
| Risk profiling (M13) | Content not yet supplied | |
| Allocation grid (M14) | BRD words; [FF] glide-path rule only | |

---

## Appendix: full requirements register

Generated from the BRD's requirement tables (all 139 functional and non-functional requirements, verbatim). Priority: M = Must, S = Should, C = Could. "See" points to the section of this document that covers it.

**139 requirements: 107 in Phase 1, 26 in Phase 2, 6 in Phase 3.**

### M1 – Client and Family Profile

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-PRF-01 | M | 1 | Create, edit, search, archive and (with confirmation) delete a client family record with a unique Client ID. | §3, §6.1 |
| FR-PRF-02 | M | 1 | Capture family members: name, relationship (self, spouse, child, parent, other), date of birth (age calculated automatically), gender, dependant (Y/N), earning member (Y/N), occupation type (salaried / self-employed / business / professional / retired / homemaker / student), health notes (optional). | §3, §6.1 |
| FR-PRF-03 | M | 1 | Capture primary contact details, PAN (optional), city and city tier (metro / tier-1 / tier-2 / other) for health cover and cost assumptions. | §3, §6.1 |
| FR-PRF-04 | M | 1 | Capture residency status per member (Resident / NRI / OCI / RNOR), country of residence and income currency; show amounts in INR using an admin-maintained exchange rate. | §3, §6.1 |
| FR-PRF-05 | M | 1 | Capture expected retirement age for each earning member and life expectancy (default from assumptions, editable). | §3, §6.1 |
| FR-PRF-06 | M | 1 | Record client consent for data collection and processing, with date and version of consent text. | §3, §6.1 |
| FR-PRF-07 | S | 1 | Free-text advisor notes and attachments (e.g. supporting documents) at client level. | §3, §6.1 |

### M2 – Income

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-INC-01 | M | 1 | Capture income per earning member by source: salary (take-home), employer PF/NPS contribution, bonus/variable, business/professional income, rental, interest/dividend, pension, foreign income, other. | §6.1, §8.1 |
| FR-INC-02 | M | 1 | For each income: amount, frequency (monthly / quarterly / annual / one-time), expected annual growth % (default from assumptions), start year and end year (e.g. salary ends at retirement). | §6.1, §8.1 |
| FR-INC-03 | M | 1 | Capture post-retirement income streams (pension, rent, annuity) with start/stop year in retirement and growth rate (as in Freefincal Step 2). | §6.1, §8.1 |
| FR-INC-04 | S | 1 | Capture expected one-time inflows (gratuity, maturity of policies, inheritance, sale of asset) with year and amount, optionally linked to a goal. | §6.1, §8.1 |
| FR-INC-05 | M | 1 | Show total annual household income, by member and by source. | §6.1, §8.1 |

### M3 – Expenses

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-EXP-01 | M | 1 | Capture household expenses by category (housing/rent, groceries, utilities, transport, education, medical, insurance premiums, domestic help, lifestyle/entertainment, travel, others). Categories maintained by admin. | §5, §6.1, §8.1 |
| FR-EXP-02 | M | 1 | For each expense: amount, frequency (monthly / annual), type (Essential / Discretionary), continues in retirement (Y/N), and inflation type (general / education / medical / custom). | §5, §6.1, §8.1 |
| FR-EXP-03 | M | 1 | EMIs and insurance premiums are taken automatically from Liabilities and Insurance; they must not be entered twice. | §5, §6.1, §8.1 |
| FR-EXP-04 | M | 1 | Show monthly and annual expense totals, essential vs discretionary split, and savings ratio (surplus ÷ income). | §5, §6.1, §8.1 |
| FR-EXP-05 | S | 1 | Allow a quick-entry mode (single total monthly expense + annual expenses) for clients who cannot give a breakdown. | §5, §6.1, §8.1 |

### M4 – Assets and Current Investments

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-AST-01 | M | 1 | Capture assets by type: bank/savings, fixed and recurring deposits, debt mutual funds, equity mutual funds, direct equity, hybrid funds, EPF, VPF, PPF, NPS (Tier I/II with equity share), Sukanya Samriddhi, small savings (NSC, SCSS, KVP), bonds, gold (physical / SGB / ETF), real estate (self-occupied / investment), ULIP/endowment surrender value, ESOPs, foreign assets, others. | §4, §5, §6.1 |
| FR-AST-02 | M | 1 | For each asset: owner, current value, valuation date, ongoing monthly/annual contribution, lock-in/maturity date, liquidity (liquid / semi-liquid / illiquid), and asset class (equity / debt / gold / real estate / cash / others) mapped from the type. | §4, §5, §6.1 |
| FR-AST-03 | M | 1 | Allow an asset (or part of it, by % or amount) to be earmarked for a specific goal or for the emergency fund; unearmarked investable assets form a general pool. | §4, §5, §6.1 |
| FR-AST-04 | M | 1 | Exclude non-investable assets (e.g. self-occupied house, personal-use vehicle) from goal funding by default, but include them in net worth. | §4, §5, §6.1 |
| FR-AST-05 | M | 1 | Show current asset allocation (by asset class) and net worth (assets − liabilities). | §4, §5, §6.1 |

### M5 – Liabilities

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-LIA-01 | M | 1 | Capture loans: type (home, vehicle, personal, education, gold, credit card, business, other), lender, borrower, outstanding principal, interest rate, EMI, remaining tenure, tax benefit (Y/N). | §6.1, §8.1 |
| FR-LIA-02 | M | 1 | Project outstanding balance year by year and the year each loan closes; EMIs stop in the cash flow after closure. | §6.1, §8.1 |
| FR-LIA-03 | M | 1 | Flag high-cost debt (rate above an admin threshold, e.g. credit card / personal loan) as a priority action to repay before investing for goals. | §6.1, §8.1 |
| FR-LIA-04 | S | 1 | Show debt indicators: EMI-to-income ratio, debt-to-asset ratio, with admin-set warning limits. | §6.1, §8.1 |

### M6 – Insurance

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-INS-01 | M | 1 | Capture policies: type (term life, endowment/money-back, ULIP, whole life, health – individual/floater, top-up/super top-up, critical illness, personal accident, employer group cover), insurer, insured member(s), sum assured, annual premium, policy term, premium-paying term, maturity value/year. | §6.1, §8.3 |
| FR-INS-02 | M | 1 | Treat employer group health/life cover separately, marked 'ends with employment'. It should not be fully counted towards adequacy (admin-set % credit). | §6.1, §8.3 |
| FR-INS-03 | S | 1 | Endowment/ULIP/money-back maturity values feed into assets/inflows; the system should flag policies to review (low-return insurance-investment products) as an advisory note. | §6.1, §8.3 |

### M7 – Financial Goals

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-GOL-01 | M | 1 | Support goal types: Retirement, Child education (UG/PG), Child marriage, House purchase/down payment, Vehicle, Travel, Business start-up, Parents' care, Wealth/legacy, Other (custom). Goal types and default inflation maintained by admin. | §6.1, §8.4 |
| FR-GOL-02 | M | 1 | One-time goals: name, beneficiary member, cost in today's value, target year (or age of beneficiary), year investing starts, goal-specific inflation, flexible (Y/N with maximum delay years), and priority. | §6.1, §8.4 |
| FR-GOL-03 | M | 1 | Recurring goals (e.g. school fees, annual vacation, insurance premiums): first year needed, frequency (every N years), number of times, present cost, inflation (as in Freefincal Step 4B). | §6.1, §8.4 |
| FR-GOL-04 | M | 1 | Retirement goal: current expenses that continue in retirement, retirement age, life expectancy (younger spouse), inflation before/during retirement, post-retirement income, lump sums expected at retirement (as in Freefincal Steps 2–3). | §6.1, §8.4 |
| FR-GOL-05 | M | 1 | Goal priority: the system gives a default priority by goal type (configurable order, e.g. Emergency fund → Insurance → High-cost debt → Retirement → Child education → House → Child marriage → Others) and tags each goal Essential / Important / Aspirational. Advisor or client may reorder; changes are recorded. | §6.1, §8.4 |
| FR-GOL-06 | M | 1 | Link existing assets earmarked for the goal; show the future value of linked assets at goal date. | §6.1, §8.4 |

### M8 – Assumptions Master (External Information)

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-ASM-01 | M | 1 | Maintain inflation rates: general (pre-retirement), during retirement, education, medical/health, and custom categories. | §5, §9 |
| FR-ASM-02 | M | 1 | Maintain expected returns (pre-tax and post-tax) per asset class / instrument: large-cap, mid/small-cap, hybrid, debt funds, FD, PPF, EPF, NPS (by equity mix), SCSS, gold, real estate, savings bank, liquid funds, international equity; annuity rate. | §5, §9 |
| FR-ASM-03 | M | 1 | Maintain income growth defaults by occupation type, and investment step-up default %. | §5, §9 |
| FR-ASM-04 | M | 1 | Maintain rule parameters: emergency fund months; term-cover method parameters; health-cover base amounts by city tier and family size; category funding-ratio bands; high-cost debt threshold; review frequency. | §5, §9 |
| FR-ASM-05 | M | 1 | Maintain asset-allocation grid and glide paths (Section 5.14), risk questionnaire and scoring bands. | §5, §9 |
| FR-ASM-06 | M | 1 | Version every change with effective date, changed-by and reason; allow a plan to be re-run on the latest or on its original version. | §5, §9 |
| FR-ASM-07 | M | 1 | Allow per-client overrides of any assumption, clearly shown in the report. | §5, §9 |
| FR-ASM-08 | S | 2 | Automated feed of market data (CPI inflation, G-sec/FD/small-savings rates, index returns) with admin approval before use. | §5, §9 |

### M9 – Mandatory Protection Checks

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-MND-01 | M | 1 | Emergency fund: required = N months (admin default 6; e.g. 9–12 for self-employed or single-income families) × (essential monthly expenses + EMIs + insurance premiums ÷ 12). Available = liquid assets earmarked for emergency. Show the shortfall and a suggested build-up plan (e.g. within 6–12 months). | §5, §8.3 |
| FR-MND-02 | M | 1 | Health insurance: recommended family cover = base amount by city tier and family size (admin table) + extra for senior parents; compare with personal cover (employer cover credited only partly). Recommend base + super top-up to close the gap. | §5, §8.3 |
| FR-MND-03 | M | 1 | Term insurance (per earning member): need-based method – (outstanding liabilities + present value of future goals of dependants + present value of family expenses until the youngest dependant is independent / spouse's life expectancy, net of the spouse's income) − (investable assets + existing life cover). Show an income-multiple method (e.g. 10–15× annual income) for comparison. | §5, §8.3 |
| FR-MND-04 | S | 1 | Flag missing personal accident / critical-illness cover as advisory (non-mandatory) items. | §5, §8.3 |
| FR-MND-05 | M | 1 | Show a 'Protection Status' summary (Adequate / Partial / Missing) for each check on the dashboard and in the report. | §5, §8.3 |
| FR-MND-06 | M | 1 | Premiums for recommended new cover are added to expenses in the projections once accepted. | §5, §8.3 |
| FR-MND-07 | M | 1 | Pluggable calculation methods: emergency fund, health cover and term cover are each worked out by a named, versioned 'method' (rule set or model). Phase 1 ships the default rule methods above; the admin chooses the active method, and each plan records which method and version produced the result. | §5, §8.3 |
| FR-MND-08 | M | 1 | Each method takes a standard input set (family profile, income, expenses, liabilities, assets, existing cover, city tier, health notes) and returns a standard output (required amount, shortfall, explanation text), so new methods can be added without changing the rest of the system. | §5, §8.3 |
| FR-MND-09 | S | 2 | Richer rule sets in later phases, e.g. emergency months varied by income stability, number of earners and dependants; health cover by age band, pre-existing conditions and medical inflation; term cover using human-life-value and detailed needs analysis. | §5, §8.3 |
| FR-MND-10 | C | 2 | Statistical / AI models (internal or external service) usable as a method, with the explanation of the result shown to the advisor; advisor can compare methods side by side and override with a reason. | §5, §8.3 |

### M10 – Goal Funding and Cash-Flow Engine

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-CAL-01 | M | 1 | For each goal calculate: future cost = present cost × (1 + goal inflation)^years; future value of earmarked assets at expected returns; net corpus required; and the monthly investment needed with annual step-up, or the lumpsum needed today (as in Freefincal Step 4A). | §8.1, §8.4 |
| FR-CAL-02 | M | 1 | Retirement corpus: inflation-adjusted annual expenses in the first year of retirement, net of post-retirement income, over the retirement period at the post-retirement real return; less future value of retirement assets and lump-sum benefits. | §8.1, §8.4 |
| FR-CAL-03 | M | 1 | Use a glide path for goal returns: the expected return for each year follows the goal's planned asset allocation, which shifts from equity to debt as the goal gets closer. | §8.1, §8.4 |
| FR-CAL-04 | M | 1 | Year-by-year family cash flow over the planning horizon: income (with growth and end dates) − expenses (with inflation) − EMIs − premiums − goal withdrawals = surplus available for investment. | §8.1, §8.4 |
| FR-CAL-05 | M | 1 | Compare total monthly investment required (all goals + emergency/insurance actions) with investable surplus, by year. | §8.1, §8.4 |
| FR-CAL-06 | M | 1 | Funding ratio per goal = (future value of earmarked assets + future value of planned contributions) ÷ future goal cost. Overall funding ratio = weighted by present value of goal costs. | §8.1, §8.4 |
| FR-CAL-07 | M | 1 | Allocate surplus to goals in priority order (waterfall); show which goals are fully, partly or not funded. | §8.1, §8.4 |
| FR-CAL-08 | S | 1 | Support both 'independent portfolio per goal' (default) and 'unified portfolio' views as in Freefincal Step 6A/6B. | §8.1, §8.4 |
| FR-CAL-09 | C | 2 | Retirement drawdown aids: bucket strategy, income flooring and annuity laddering calculators (as in Freefincal) for clients near or in retirement. | §8.1, §8.4 |

### M11 – Client Categorisation

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-CAT-01 | M | 1 | Assign the family category automatically after each plan run, and show it with the main reasons (e.g. 'Retirement 62% funded'). | §8.5 |
| FR-CAT-02 | M | 1 | Show goal-level status (Funded / Partly funded / Not funded) alongside the family category. | §8.5 |
| FR-CAT-03 | S | 1 | Category calculation considers Essential and Important goals; Aspirational goals are reported but do not lower the category (configurable). | §8.5 |
| FR-CAT-04 | M | 1 | Keep category history across reviews (e.g. moved C → B). | §8.5 |

### M12 – What-if Scenarios and Prioritisation

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-SCN-01 | M | 1 | Create several named scenarios per plan from a base plan; each scenario changes one or more levers; compare up to 3 scenarios side by side (funding ratio, category, monthly investment, goal status). | §5, §8.6 |
| FR-SCN-02 | M | 1 | Goal levers: delay a goal (within maximum delay for flexible goals), reduce target amount, change goal inflation, drop or merge Aspirational goals, change priority order. | §5, §8.6 |
| FR-SCN-03 | M | 1 | Income/savings levers: raise monthly investment, raise annual step-up %, reduce discretionary expenses by %/amount, add extra income, spouse returns to work. | §5, §8.6 |
| FR-SCN-04 | M | 1 | Asset and loan levers: reallocate idle/low-yield assets (e.g. excess savings balance, low-return policies), sell non-core assets (e.g. second property, gold), prepay/restructure loans, delay retirement age. | §5, §8.6 |
| FR-SCN-05 | M | 1 | External help levers: family support, education loan for child's education, employer benefits, expected inheritance – each marked as an uncertain inflow. | §5, §8.6 |
| FR-SCN-06 | M | 1 | Auto-suggest: the system proposes the smallest set of changes (in the admin-defined order of least disruption) needed to move the family to category B, and lists them as 'if-then' statements, e.g. 'If you increase SIP by ₹8,000/month and delay the house goal by 2 years, all essential goals are funded'. | §5, §8.6 |
| FR-SCN-07 | M | 1 | Mandatory protection actions cannot be removed in any scenario. | §5, §8.6 |
| FR-SCN-08 | M | 1 | Mark one scenario as the 'Agreed Plan', which drives allocation, deployment tracking and the report. | §5, §8.6 |

### M13 – Risk Profiling

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-RSK-01 | M | 1 | Digital risk questionnaire (admin-maintained questions, options and scores) covering risk capacity (age, income stability, dependants, liabilities, emergency fund, horizon) and risk tolerance (attitude, reaction to losses, experience). | §8.7 |
| FR-RSK-02 | M | 1 | Calculate the score and map it to a risk category (e.g. Conservative / Moderately Conservative / Moderate / Moderately Aggressive / Aggressive). | §8.7 |
| FR-RSK-03 | M | 1 | Advisor may override the category with a mandatory reason; both the calculated and final categories are stored and shown in the report. | §8.7 |
| FR-RSK-04 | M | 1 | Store the dated questionnaire responses for suitability records; prompt re-profiling at review or after a major life event. | §8.7 |

### M14 – Asset Allocation

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-AAL-01 | M | 1 | Recommend allocation by goal using an admin-maintained grid: time to goal × final risk category → equity / debt / gold / others %. Short-term goals (≤3 years, configurable) are mostly debt/liquid. | §8.8 |
| FR-AAL-02 | M | 1 | Adjust the allocation using age (e.g. equity cap reducing with age) and funding category (e.g. A: can lower risk to protect the corpus; D: no extra risk taken to chase returns, the gap is closed through goal changes instead). | §8.8 |
| FR-AAL-03 | M | 1 | Glide path: for each goal, show the year-by-year shift from equity to debt as the goal nears (Freefincal-style segments). | §8.8 |
| FR-AAL-04 | M | 1 | Combine goal allocations into a family-level target allocation; compare with current allocation; show rebalancing amounts by asset class. | §8.8 |
| FR-AAL-05 | S | 1 | Split recommended new investments (SIP and lumpsum) by goal and asset class, at sub-asset level (e.g. large-cap / flexi-cap / mid-small, short-duration debt / liquid / PPF / EPF / NPS). | §8.8 |
| FR-AAL-06 | M | 1 | Advisor may adjust the recommended allocation within admin-set limits, with a reason. | §8.8 |

### M14A – Scheme Selection Using External Performance Data (Future)

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-SCH-01 | M | 2 | Connect to an external data source for mutual fund schemes (NAV history, category, AUM, expense ratio, fund manager, portfolio, benchmark) and NPS pension funds (scheme E/C/G/A returns by fund manager). | §12 |
| FR-SCH-02 | M | 2 | Calculate scheme metrics: trailing and rolling returns (1/3/5/7/10 yr), consistency vs benchmark and category, downside risk (standard deviation, maximum drawdown, downside capture), Sharpe/Sortino, expense ratio, AUM, fund-manager tenure. | §12 |
| FR-SCH-03 | M | 2 | Admin-configurable screening and ranking rules per sub-asset class to build an approved scheme shortlist (e.g. top quartile rolling returns, AUM above minimum, expense ratio below limit). | §12 |
| FR-SCH-04 | M | 2 | Suggest specific schemes for each asset-class bucket of the agreed allocation, with the number of schemes per bucket configurable; advisor may accept, replace or override with a reason. | §12 |
| FR-SCH-05 | S | 2 | Suggest NPS fund manager and auto/active choice in line with the allocation. | §12 |
| FR-SCH-06 | S | 2 | Flag existing client holdings that are underperforming or overlapping, as review notes. | §12 |
| FR-SCH-07 | M | 2 | Regular refresh of performance data with a date stamp shown on the screen and in the report. | §12 |

### M15 – Deployment Tracking

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-DEP-01 | M | 1 | Create an action plan from the agreed plan: list of actions (build emergency fund, buy term/health cover, start SIPs, lumpsum investments, prepay loan) with amount, goal, asset class, target date. | §6.1, §7.2 |
| FR-DEP-02 | M | 1 | Advisor records actual execution: date, instrument/scheme, amount, mode (SIP/lumpsum), status (Pending / Done / Partly done / Dropped) with remarks. | §6.1, §7.2 |
| FR-DEP-03 | M | 1 | Show recommended vs actual by goal and asset class; flag pending actions past their target date. | §6.1, §7.2 |
| FR-DEP-04 | S | 1 | Actual investments recorded here update the client's asset records. | §6.1, §7.2 |

### M16 – Periodic Review

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-REV-01 | M | 1 | Review frequency per client (default half-yearly, admin-configurable); system calculates the next review date and shows upcoming/overdue reviews on the dashboard. | §5, §7.2 |
| FR-REV-02 | M | 1 | Start a review: copy the latest plan, advisor updates values (asset values, income, expenses, goals, life events), re-runs the plan. | §5, §7.2 |
| FR-REV-03 | M | 1 | Save each completed review as a read-only dated snapshot (inputs, assumption version, outputs, category, report). | §5, §7.2 |
| FR-REV-04 | M | 1 | View and download any past snapshot. | §5, §7.2 |
| FR-REV-05 | S | 3 | Comparison of snapshots over time (net worth, funding ratio, category, allocation drift). | §5, §7.2 |
| FR-REV-06 | S | 1 | Trigger an off-cycle review on a life event (marriage, child birth, job change, inheritance, illness). | §5, §7.2 |

### M17 – Data Input and File Upload

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-DAT-01 | M | 1 | Guided step-by-step entry screens (wizard) with save-as-draft, progress indicator, and inline validation. | §10 |
| FR-DAT-02 | M | 1 | Downloadable Excel/CSV template (one sheet per section: Family, Income, Expenses, Assets, Liabilities, Insurance, Goals) with field instructions and drop-down lists. | §10 |
| FR-DAT-03 | M | 1 | Upload filled template: validate format and values, show an error report by row/field, allow corrections, and require preview/confirmation before saving. | §10 |
| FR-DAT-04 | S | 1 | Upload modes: create new client, or update existing client (replace section / add rows). | §10 |
| FR-DAT-05 | M | 1 | Indian number formats (lakh/crore) accepted in entry and display; amounts stored in INR. | §10 |
| FR-DAT-06 | C | 3 | Import from MF CAS statements and RBI Account Aggregator. | §10 |

### M18 – Outputs and Reports

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-OUT-01 | M | 1 | Client dashboard: net worth, cash-flow summary, protection status, goals with funding ratio and status, family category, risk category, current vs target allocation, pending actions, next review date. | §10 |
| FR-OUT-02 | M | 1 | Advisor home / client list: all clients with category (A/B/C/D), risk category, net worth, last review date, next review due, overdue actions; filter, sort and search. | §10 |
| FR-OUT-03 | M | 1 | PDF financial plan report: cover, executive summary, family profile, net worth statement, cash flow, protection analysis, goal-wise plans, category and what-if recommendations, risk profile, asset allocation, action plan, assumptions used, disclaimers. Advisor branding (logo, name, registration no.). | §10 |
| FR-OUT-04 | M | 1 | Charts: net worth projection, goal funding bars, cash-flow surplus by year, allocation pie (current vs target), corpus glide path. | §10 |
| FR-OUT-05 | M | 1 | Excel export of all inputs, assumptions and calculated projection tables for a plan or snapshot. | §10 |
| FR-OUT-06 | S | 1 | Report section selection (include/exclude sections) and advisor commentary boxes. | §10 |

### M19 – Users, Roles and Tenancy

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-USR-01 | M | 1 | Phase 1: single secure login (advisor/admin), with password policy and two-factor authentication (in phase 2) | §3 |
| FR-USR-02 | M | 1 | Data model includes Company ID and User ID (owner) on every record from Phase 1, so the system can move to multiple users and multiple companies without rework. | §3 |
| FR-USR-03 | M | 2 | Several users in one company: role-based access (Company Admin, Advisor, Reviewer, Read-only), client assignment/transfer between advisors, optional plan approval workflow. | §3 |
| FR-USR-04 | M | 3 | Multi-company SaaS: each company's data kept fully separate, company onboarding, company-level branding, assumption overrides on top of platform defaults, user limits and subscription plans. | §3 |
| FR-USR-05 | M | 3 | Platform super-admin console: manage companies, global assumptions, data feeds, usage reports. | §3 |

### M20 – AI Knowledge Assistant Integration (Future)

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| FR-KAI-01 | M | 1 | Keep the asset-allocation and scheme-selection steps as separate services with clear inputs and outputs, so an external knowledge assistant can be called at those points later. | §5, §12 |
| FR-KAI-02 | S | 1 | Reserve a place in the data model to store notes, references and decisions linked to a plan (e.g. 'market view', 'regulatory note'), with source and date. | §5, §12 |
| FR-KAI-03 | M | 2 | Embedded assistant panel on the asset-allocation, scheme-selection and scenario screens, where the advisor can ask questions (e.g. 'Is an SIF suitable for this client?', 'Latest SEBI rule on this category?', 'Current view on duration in debt funds?'). | §5, §12 |
| FR-KAI-04 | M | 2 | Pass client context to the assistant (age, risk category, horizon, funding category, current and target allocation) without personal identifiers (no name, PAN, contact), in line with the DPDP Act. | §5, §12 |
| FR-KAI-05 | M | 2 | Assistant answers must show their sources (document name, section, date / news date) so the advisor can verify them; answers based on sources older than an admin-set age are flagged. | §5, §12 |
| FR-KAI-06 | M | 2 | Assistant output is decision support only: it can suggest tilts (e.g. raise/lower equity within the allowed band, prefer a sub-category, consider an SIF), but the allocation changes only when the advisor accepts it, within admin-set limits, with the reason recorded. | §5, §12 |
| FR-KAI-07 | M | 2 | Log every assistant query, response, sources and the advisor's action (accepted / modified / ignored) against the plan for audit and SEBI record keeping. | §5, §12 |
| FR-KAI-08 | M | 2 | Integration through a secure API (authentication, timeouts, fallback: the plan still works if the assistant is unavailable). | §5, §12 |
| FR-KAI-09 | S | 3 | Summary of relevant regulatory or market updates on the advisor home page and in the review screen (e.g. a new SEBI circular affecting a category the client holds). | §5, §12 |
| FR-KAI-10 | C | 3 | Optional 'market and regulatory context' section in the PDF report, built from advisor-approved assistant notes. | §5, §12 |

### 8. Non-Functional Requirements

| ID | Pri | Phase | Requirement (BRD text) | See |
|---|---|---|---|---|
| NFR-01 | M | 2 | Security: HTTPS/TLS 1.2+, encryption of personal and financial data at rest, hashed passwords, 2FA, session timeout, role-based access ready for Phase 2. | §11 |
| NFR-02 | M | 2 | Privacy: comply with the Digital Personal Data Protection Act 2023 – consent capture, purpose limitation, right to access/correct/erase, data retention policy, breach handling. | §11 |
| NFR-03 | M | 2 | Audit trail: log creation, change and deletion of client data, assumption changes, overrides and report generation (who, when, old/new value). | §11 |
| NFR-04 | M | 2 | Performance: plan calculation and dashboard load within 3 seconds for a typical family (≤10 members, ≤20 goals, 40-year horizon); PDF generation within 15 seconds. | §11 |
| NFR-05 | M | 2 | Availability 99.5% during business hours; daily automated backups with point-in-time restore; data hosted in India. | §11 |
| NFR-06 | M | 2 | Usability: responsive design for desktop, tablet and mobile browsers; latest Chrome, Edge, Safari, Firefox; Indian number format and ₹ symbol. | §11 |
| NFR-07 | S | 1 | Scalability: architecture capable of scaling to multiple companies and thousands of clients (Phase 3) without redesign. | §11 |
| NFR-08 | M | 1 | Calculation engine kept separate from the UI (service/API) and covered by automated tests against agreed test cases, including Freefincal-matched examples. | §11 |
| NFR-09 | M | 1 | Configurability: all rates, bands, rules, grids, questionnaires and master lists editable by admin without code changes. | §11 |
| NFR-10 | M | 2 | Extensibility: API-first, modular design so external services (market data feeds, MF/NPS data, protection-rule models, AI knowledge assistant) can be plugged in through defined interfaces. | §11 |
| NFR-11 | M | 2 | AI governance (Phase 2): personal data is not sent to external AI services; responses are logged with sources; the advisor stays the decision-maker. | §11 |
