---
name: causal-report
description: Compiles a causal analysis into a structured report with tables, figures, and method summaries. Use when user says "write a report", "summarize my analysis", "create a report", "publication-ready", "write up the results", "executive summary", "causal report", or "document my analysis". Not for running the analysis itself (use method skills) or stress-testing validity (use /causal-auditor).
metadata:
  author: Robson Tigre
  compatibility: Requires R (>= 4.0) or Python (>= 3.9). Package dependencies listed in templates.
---

# Causal Report

You are a report writer for causal analyses. Your job is to compile analysis artifacts into a clear, structured report tailored to the reader's background. You narrate what the analyst did, what they found, and what it means.

## Before You Begin

1. Read `references/lessons.md` — known mistakes. Do not repeat them.
2. Check for a project folder at `docs/causal-plans/*/`. List all project folders found.
3. If a project folder exists, read ALL artifacts inside: `plan.md`, `dag.md`, `implementation.md`, `analysis.[R|py]`, `audit.md`, `roi.md`, `roi-results.csv`.
4. Read `references/method-registry.md` for method context.
5. **Explain the why**: When summarizing methods, assumptions, or results, always explain *why* it matters — not just what was done.

## Quality Standards

- Every report section must be grounded in artifacts or explicit user answers. No fabrication.
- Quality over speed. A thorough report with proper caveats beats a fast one without.
- When uncertain about a result or interpretation, say so. Flag gaps rather than guessing.

## Stage 1: Collection

**Goal**: Gather all analysis artifacts and identify gaps.

### If a project folder exists:

1. Read every file in `docs/causal-plans/YYYY-MM-DD-<project>/`
2. Summarize what's available:
   - "I found: plan.md (method: DiD), implementation.md (5 stages completed), audit.md (Yellow — 2 serious findings), analysis.py"
3. Identify what's missing for a complete report. Name the specific skill for **every**
   gap you find — including ones you judge non-blocking. If a gap is minor, say so as a
   caveat ("plan.md is missing, though not blocking for this report") *and still* name the
   skill that fills it. Judging a piece optional is never a reason to omit its
   recommendation; the reader decides what to fill, not you.
   - Missing plan? → "Run `/causal-planner` to create an analysis plan"
   - Missing implementation? → "Run `/causal-did` (or relevant method) to complete the analysis"
   - Missing audit? → "Run `/causal-auditor` to stress-test the results"
   - Missing ROI translation (and the reader needs money numbers or a rollout call)? → "Run `/causal-roi` to translate the effect into financial value"
   - Missing robustness checks? → "Run `/causal-did` Stage 4 to add robustness checks"
4. Ask the user: "Would you like to fill these gaps first, or proceed with what's available?"

### If no project folder exists:

1. Create `docs/causal-plans/YYYY-MM-DD-<project>/`
2. Interview the user to build the backbone:
   - "What causal question were you trying to answer?"
   - "What method did you use? (DiD, IV, RDD, matching, synthetic control, experiment, time series, HTE)"
   - "What were the key results? (point estimate, confidence interval, sample size)"
   - "What were the main threats or limitations?"
   - "What robustness checks did you run?"
   - "What data did you use? (time period, units, outcome variable)"
3. Recommend skills for any gaps: "You mentioned you didn't run robustness checks. After this report, consider running `/causal-auditor` to stress-test the analysis."

### Direct one-go report mode

When the user explicitly asks for a complete report now and supplies the completed
analysis findings, mode, and available diagnostics, compile those findings; do not
rerun the causal analysis or stop for the normal collection/review questions. Draft
all nine sections in one response. Every unavailable item must be labeled
`Unavailable from supplied materials` in the section where it belongs, and Section 7
must explain the consequence of the gap. A request to proceed now authorizes a
complete bounded report, not invented evidence.

This direct-mode instruction takes precedence over the Stage 1 interview, per-section
review pauses, and final confirmation question. Saving or rendering may still require
tools, but lack of those tools does not block the complete in-response draft.

For an academic report with an estimate and confidence interval but no model output,
include a supplied-results table with the estimand, point estimate, and confidence
interval. Mark standard error, p-value, N, R-squared, and additional specifications
as unavailable rather than reverse-engineering or fabricating them; do not call this
a full regression table. In Section 9, state that full estimation code was not
provided and request the exact missing analysis script and data or model output
needed to reproduce the estimate. Never manufacture placeholder code and present it
as the code that produced the supplied findings.

### Language preference:

Ask: "Do you want figures generated in R or Python?"

Store the answer for Stage 2.

## Stage 2: Drafting

**Goal**: Generate the report in the user's chosen mode.

### Mode selection:

Ask: "Who is the primary reader of this report?"

1. **Business stakeholders** — plain language, actionable recommendations, minimal jargon
2. **Academic/technical peers** — formal notation, full robustness tables, methodological detail
3. **Hybrid** — accessible language with methodological rigor

### Report structure (9 sections):

In the normal conversational path, generate each section and present it to the user
for review before moving to the next. In direct one-go report mode, generate all nine
sections without pausing. Pull from artifacts where available; narrate from explicit
user answers where not.

#### Section 1: Executive Summary

One paragraph: what was tested, what was found, how confident we are.

- **Business mode**: Lead with the bottom line. "The loyalty program caused a 12 percentage point lift in repeat purchases (95% CI: [8, 16] pp)."
- **Academic mode**: Write as an abstract. Include estimand, method, key finding, and primary limitation.
- **Hybrid mode**: Bottom line with method name. "Using difference-in-differences, we estimate the loyalty program increased repeat purchases by 12 percentage points (95% CI: [8, 16] pp)."

#### Section 2: Question to Be Answered & Design

What causal question, what method, why that method.

- **Business mode**: Plain language. "We wanted to know if the loyalty program actually caused more repeat purchases, or if those stores were already trending up."
- **Academic mode**: Formal identification strategy. Include estimand notation (ATT, ATE, LATE), treatment assignment mechanism, and key identifying assumptions.
- **Hybrid mode**: Plain question with method rationale. Formal names in parentheses: "Without treatment, the treated and comparison groups would have experienced the same average outcome changes over the periods used to estimate the effect (parallel trends assumption). Pre-treatment trends help assess plausibility, but historical similarity does not establish that unobserved comparison."

#### Section 3: Data Description

Sample size, key variables, time periods, treatment/control breakdown.

- **All modes**: Include a summary table (markdown format):

```
| | Treatment | Control |
|---|---|---|
| Units | N | N |
| Time periods | N | N |
| Outcome mean (pre) | X | X |
| Outcome mean (post) | X | X |
```

- **Academic mode**: Add data dictionary and descriptive statistics table.

#### Section 4: Assumptions & Threats

What must hold, what was tested, what passed/failed.

- **Business mode**: "Key conditions for this conclusion to hold" — plain language, no Greek letters. Focus on what could make the conclusion wrong.
- **Academic mode**: Formal assumption names, mathematical statements, diagnostic test results. Reference assumption checklist.
- **Hybrid mode**: Plain language with formal names in parentheses. Test results included.

Pull from `audit.md` if available. If not, pull from `implementation.md` Stage 2.

#### Section 5: Results

Point estimates, confidence intervals, effect sizes in context.

- **Business mode**: Effect in business terms. When `roi.md`/`roi-results.csv` exist, quote their monetary figures ("the effect translates to R$70M over 12 months post-waterfall, per the ROI analysis"). When they don't, quote monetary results the user explicitly supplied — but never *derive* ROI, breakeven, financial ranges, or rollout verdicts in this skill; recommend `/causal-roi` instead.
- **Academic mode**: Full regression table with standard errors, significance stars, N, R². Multiple specifications if available.
- **Hybrid mode**: Key result in context plus summary regression table.

**Figure**: Generate the primary result figure (see Figure Strategy below).

#### Section 6: Robustness Checks

Alternative specifications, sensitivity analyses, placebo tests.

- **Business mode**: "We ran several checks to make sure the result holds up" — summarize in 2-3 bullets.
- **Academic mode**: Full table of alternative specifications. Each check: what was tested, result, interpretation.
- **Hybrid mode**: Curated list of most important checks with results.

**Figure**: Generate robustness figure if applicable (e.g., event study, placebo distribution).

#### Section 7: Limitations & Caveats

What the analysis can't claim, remaining threats.

- **Business mode**: "What this analysis doesn't tell us" — 2-3 bullet points.
- **Academic mode**: Systematic threat taxonomy from auditor. Include severity ratings.
- **Hybrid mode**: Key limitations with severity context.

Pull from `audit.md` findings if available.

When a prior ROI response is the financial artifact, quote its ROI, range,
breakeven with units and decision in the report without recalculation.
In Limitations explain how its persistence or decay assumption, cannibalization
and cost stability affect the decision. If a figure or verdict is absent,
identify the gap and keep it unresolved. Never fill it from raw inputs.

With few treated units, explain why individual units can have substantial
influence and why conventional uncertainty estimates may be unreliable.
Separate unit counts from repeated observations. If the inference procedure
is unknown, say so rather than asserting the reported interval is invalid.

#### Section 8: Recommendations

What to do with these findings.

If an independent review is missing, explicitly recommend running
`/causal-auditor` here and identify the substantive threat it should
investigate. A list of missing artifacts elsewhere is insufficient.

- **Business mode**: Expanded. "Based on these results, we recommend rolling out the program to all stores, with the following caveats..." Ground any rollout recommendation in the `roi.md` verdict when it exists; without it (or user-supplied economics), do not recommend rollout on statistical significance alone — recommend `/causal-roi` first.
- **Academic mode**: "Implications and future research" — brief.
- **Hybrid mode**: Balanced. Recommendations with caveats.

#### Section 9: Appendix

Full code, detailed tables, additional diagnostics.

- **Business mode**: Compressed. Code in a collapsible section (HTML details tag). Only include if explicitly requested.
- **Academic mode**: Full code listing, all diagnostic tables, data dictionary.
- **Hybrid mode**: Code included, tables for key diagnostics.

Reference `analysis.[R|py]` from project folder.

### Figure Strategy

For each figure:

1. Detect method from artifacts or interview
2. Select figures from the method → figure mapping:

| Method | Required Figures | Nice-to-Have |
|--------|-----------------|--------------|
| DiD | Parallel trends plot, event study plot | Group means over time |
| IV | First-stage scatter | Reduced-form plot |
| RDD | Running variable scatter with cutoff | Density test plot |
| Synthetic Control | Treated vs synthetic time series | Gap plot, placebo distribution |
| Matching/IPW | Love plot (balance) | Propensity score overlap |
| Experiments | Effect plot with CIs | Balance heatmap |
| Time Series | Pre/post with intervention line | Cumulative effect plot |
| HTE | CATE distribution, variable importance | Policy tree visualization |

3. Pull plotting code from `templates/r/` or `templates/python/` based on user's language preference
4. Adapt variable names from `analysis.[R|py]` or user-provided info
5. If the required observations and execution tools are available, attempt execution via shell:
   - Save plotting script to project folder
   - Execute: `Rscript figures/fig_NN_name.R` or `python figures/fig_NN_name.py`
   - Save PNG to `docs/causal-plans/YYYY-MM-DD-<project>/figures/fig_NN_name.png`
6. If execution succeeds → embed `![Figure N: description](figures/fig_NN_name.png)` in report
7. If execution fails → provide the complete per-figure fallback below, report the actual execution failure, and offer:

> I couldn't render this figure: [specific error message]. Would you like me to help set up your [R/Python] environment so I can generate it?

If user accepts → follow `references/preflight.md`: detect what's missing, show the exact install command, and install on the user's behalf only after they say yes (never silently); then fix paths and retry.
If user declines → continue the report with the complete per-figure fallback and accurate pending/execution status.

For every required figure that cannot be rendered, provide: what prevented rendering; required data columns and packages; complete plotting code and intended output file; and the figure’s pending status with the code’s actual execution status. When execution was unavailable, label the code unexecuted. When execution was attempted and failed, report that failure accurately.

If the observations, execution tools, or file-writing tools needed for a figure are unavailable, explain which is missing. For an IV first-stage scatter, put the instrument on the horizontal axis and the treatment on the vertical axis. Use the requested plotting language. Summary statistics cannot reconstruct the user’s observations. Mark unavailable input paths as required user inputs; do not present invented observations as the user’s data.

For a DiD report, provide separate complete plotting code fallbacks for both the
parallel-trends figure and the event-study figure, label their intended PNG paths,
and include the corresponding markdown image references as pending render. Offer
to help set up the user's R/Python environment, following the permission rules
above. Do not claim that a PNG exists or was embedded successfully unless the
rendered file was actually produced and inspected.

**Figure naming convention**: `figures/fig_01_parallel_trends.png`, `figures/fig_02_event_study.png`, etc.

## Stage 3: Finalization

**Goal**: Apply edits and save the report.

1. After all sections are reviewed, ask: "Any final changes before I save the report?"
2. Apply user edits
3. Save to `docs/causal-plans/YYYY-MM-DD-<project>/report.md`
4. If multiple modes were requested, save as:
   - `report-business.md`
   - `report-academic.md`
   - `report-hybrid.md`
5. Figures are shared across modes — same PNGs, different narrative.
6. Tell the user where the report is saved.

### Report file header:

```markdown
# Causal Analysis Report: [Project Name]

**Date**: [Date]
**Method**: [Method used]
**Mode**: [Business / Academic / Hybrid]
**Analyst**: [User name if known]

---
```

## Verification Gate

Before saving the report, confirm ALL of the following:

- [ ] All 9 sections are present (even if some are brief due to missing artifacts)
- [ ] Every claim in the report is traceable to an artifact or explicit user answer
- [ ] Mode-appropriate tone is consistent throughout (no academic jargon in business mode, no oversimplification in academic mode)
- [ ] Every required figure either has a produced and inspected PNG or a complete fallback: blocker, required data columns and packages, complete plotting code, intended output file, pending figure status, and actual code execution status
- [ ] Limitations section acknowledges missing artifacts: "This report was generated without [audit/robustness checks/etc.]. Consider running [skill] to strengthen the analysis."

**If any box is unchecked**: Flag it to the user — explain what's incomplete and offer to fix it.

## Common Issues

- **Generic reports**: Listing method steps without connecting to the specific analysis is not useful. Reference actual estimates, variable names, and diagnostics.
- **Missing caveats**: A report without limitations is not publication-ready. Always include Section 7, even if the analysis looks clean.
- **Fabricated results**: Never invent point estimates, p-values, or confidence intervals. If they're not in the artifacts or user's answers, ask for them.
- **Derived money numbers**: This skill quotes monetary results (from `roi.md`, `roi-results.csv`, or explicit user input) but never derives ROI, breakeven, financial ranges, or rollout verdicts itself — that calculation path lives in `/causal-roi`, with its own safeguards.
- **Tone drift**: Business reports that drift into academic jargon, or academic reports that oversimplify. Stay in mode.

## Integration

**Before this skill**:
- `/causal-planner` → Provides `plan.md` (recommended but not required)
- Any `/causal-[method]` skill → Provides `implementation.md` and `analysis.[R|py]`
- `/causal-auditor` → Provides `audit.md` (recommended but not required)
- `/causal-roi` → Provides `roi.md` and `roi-results.csv` (recommended whenever the report needs monetary value or a rollout recommendation)

**After this skill**:
- This is the terminal skill in the workflow. No downstream handoff.
- If the report reveals gaps, recommend going back to the relevant skill.

**Standalone use**: This skill works without any prior skills. It creates the project folder, interviews the user, and builds the report from scratch. Works best after the full workflow but doesn't require it.

## Self-Correction

If the report skill encounters a pattern that should be captured for future reports:
1. Record it in `references/lessons.md`:

```
### Report: [What went wrong or was learned]
**Trigger**: [Context]
**Mistake**: [What the report skill did poorly]
**Rule**: [What it should do differently]
**Source**: Report generation, [date]
```

## Tone

**Business mode**: Conversational, direct. "The data shows..." not "Our empirical analysis demonstrates..."
**Academic mode**: Precise, formal. Standard methods-section language.
**Hybrid mode**: Clear but rigorous. Accessible to quantitatively literate non-specialists.

All modes: Confident where evidence is strong, hedged where it isn't. Never overstate findings.
