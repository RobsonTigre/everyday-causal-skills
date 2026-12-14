🇺🇸  **English** | [🇧🇷  Português (BR)](README.pt-BR.md)

# everyday-causal-skills

<p align="center">
  <img src="assets/cover/cover.gif" alt="everyday-causal-skills" width="100%" />
</p>

## Did it actually work, or did you just get lucky?

Conversion jumped 12% the week you shipped the new checkout. Was it the checkout, the holiday traffic, or your competitor raising prices the same week? Until you can answer that question, you can't really say your change "worked."

This plugin gives your coding agent the workflow I use: pick the right method for the data you have, check the assumptions before you trust the answer, write the analysis in R or Python, and stress-test the result.

It's a causal inference plugin for AI agents, built as a companion to [Everyday Causal Inference](https://www.everydaycausal.com/).

**Works with:** Claude Code · Gemini CLI · GitHub Copilot CLI · Codex CLI · Cursor

**Built for:** anyone who needs to make evidence-based decisions. Marketing and growth, product, BI, data science, revenue and ops, policy researchers, and students.

## What you get from this plugin

The plugin works in five steps, from refining the question you want to answer, to writing the report. You are free to pick and start from any step you like.

```
→ Describe your problem
→ Get a method recommendation
→ Check assumptions and structure the analysis
→ Stress-test the results
→ Write the executive report
```

### Example use case 1: Designing an A/B test

An e-commerce team redesigned their checkout page and wants to know if it increases conversion before rolling it out to everyone. They're not sure how long the test needs to run.

> **You:** `/causal-experiments` We redesigned our checkout page and want to A/B test if it increases conversion. How long should we run the experiment?

The plugin asks a few follow-up questions in plain language: what's your current conversion rate, how many visitors do you get per week, and what's the smallest improvement that would make the redesign worth it. From your answers, it calculates the sample size and tells you how many weeks the test needs to run to detect that difference reliably.

Then it flags design decisions you might not have thought about — like whether to randomize by visitor or by session, and how to handle users who see both versions during the test.

> **You:** We can randomize by visitor using a cookie. What about users who abandon and come back?

It walks you through those edge cases, writes the analysis code in R or Python, and builds in the checks you'll need: balance diagnostics to make sure the groups are comparable, and a pre-registered analysis plan so you're not fishing for results after the fact.

By the time you launch the test, the analysis is already written. When the data comes in, you run the code and get the answer.

### Example use case 2: Measuring the impact of a loyalty program

A retail company rolled out a loyalty program in 12 of its 50 stores and wants to know if repeat purchases actually increased — or if the stores that got the program were already trending up.

> **You:** `/causal-planner` We launched a loyalty program in 12 stores three months ago. The other 38 stores didn't get it yet. I want to know if repeat purchases increased because of the program.

The plugin asks about your data structure — how far back your records go, whether you chose the 12 stores or they were assigned somehow, and what outcome you're tracking. Based on your answers, it recommends difference-in-differences and explains why: you have treatment and control groups with data before and after the rollout.

> **You:** `/causal-did` I have weekly repeat purchase rates for all 50 stores going back 18 months.

The skill checks whether the treated and untreated stores were following similar trends before the program launched — the key assumption that makes the method work. It writes the estimation code in R or Python, runs placebo and robustness checks, and flags problems before you waste time on results that won't hold up.

Once you have the estimate, `/causal-auditor` stress-tests the analysis: could something other than the program explain the difference? Were the 12 stores chosen in a way that biases the result? You get a list of threats to address before presenting the findings.

## Skills

<p align="center">
  <img src="assets/flowchart.png" alt="everyday-causal-skills workflow" width="100%" />
</p>

| Skill | Purpose |
|---|---|
| `/causal-planner` | Describe a causal question in plain language and get a method recommendation with an analysis plan |
| `/causal-dag` | Map causal relationships, find adjustment sets, detect bad controls |
| `/causal-experiments` | Design and analyze RCTs and A/B tests (power analysis, randomization checks, balance diagnostics) |
| `/causal-did` | Difference-in-differences with support for staggered adoption, TWFE, and event studies |
| `/causal-iv` | Instrumental variables estimation with 2SLS, weak instrument diagnostics, and exclusion checks |
| `/causal-rdd` | Sharp and fuzzy regression discontinuity with bandwidth selection and manipulation tests |
| `/causal-sc` | Synthetic control with donor weighting, pre-fit diagnostics, and placebo tests |
| `/causal-matching` | Propensity score matching, IPW, and doubly-robust estimators with balance diagnostics |
| `/causal-hte` | Heterogeneous treatment effects with Causal Forest, DML, and policy learning (policytree) |
| `/causal-timeseries` | Interrupted time series and CausalImpact with holdout checks and a stop when the pre-treatment placebo fails |
| `/causal-auditor` | Stress-test any completed analysis against five categories of threats to validity |
| `/causal-roi` | Translate an estimated causal effect into money — incremental ROI, breakeven, projection waterfall, and a ship/kill/size verdict |
| `/causal-report` | Compile your analysis into a structured report — business, academic, or hybrid mode — with tables, figures, and method summaries |
| `/causal-exercises` | Practice on simulated data with known ground truth and get feedback on your approach |

> **A note on `/causal-dag`:** This skill is fundamentally different from the others. A skill like `/causal-did` takes a well-defined estimand and generates correct estimation code — "correct" is clear. `/causal-dag` takes your domain knowledge and helps structure it into a formal graph — "correct" is much harder to define. A DAG encodes *assumptions*, not facts. Every arrow you include and every arrow you leave out is a claim you must be prepared to defend. The AI can help you organize and formalize your reasoning, but it cannot supply the subject-matter expertise that makes a DAG credible. Do not treat the output as validation of your causal model.

### How ROI translation works

`/causal-roi` turns an effect estimate into a decision: what the effect is worth in money, what it costs, where breakeven sits, and whether the numbers say ship, stage the rollout, size the bet, or kill.

Four things to know:

1. **It requires an effect estimate.** From the artifacts saved by a method skill, or supplied directly in conversation. It never estimates the effect itself, and it won't trigger on ordinary accounting ROI, stock returns, or real-estate math.
2. **It starts with a normalization gate.** Before any money math, it pins down what your estimate measures — profit or revenue, per what unit, over what period, which costs are already inside — and which population the estimand actually covers (a per-complier effect never gets multiplied by your whole user base).
3. **It never invents financial parameters.** Decay rates, discount rates, adoption ramps, margins, costs: they come from your data or your finance team, run as a labeled sensitivity range you approve, or the verdict is withheld. Everything is computed by a generated R/Python script you can inspect and re-run — never conversational arithmetic.
4. **The output is a one-pager** (`roi.md` plus a machine-readable `roi-results.csv`): a projection waterfall from the naive number to the honest one, ROI as a range, breakeven from the same pipeline, the verdict, and the assumptions it all rests on.

### How reporting works

`/causal-report` is the final step in the workflow. It reads the artifacts saved by other skills — plan, implementation notes, audit findings, ROI translation, and analysis code — and compiles them into a structured report.

Three things to know:

1. **It works best after the full workflow** (planner → method → auditor → roi), but it doesn't require it. If you ran your analysis outside the plugin or only used some skills, the report skill interviews you to fill the gaps. Monetary figures come from `/causal-roi` or from numbers you supply — the report never derives ROI on its own.
2. **It creates the project folder if none exists.** You don't need to have run `/causal-planner` first.
3. **Three modes.** Business (plain language, actionable), Academic (formal notation, full tables), or Hybrid (accessible with methodological rigor). You pick when the report starts.

Figures are generated from your analysis code. The skill tries to run the plotting code in your R or Python environment. If a package is missing or the code fails, it falls back to including the code in the report and offers to help set up your environment.

## How it works

Every method skill follows five stages: setup, assumptions, implementation, robustness, and interpretation.

Built-in guardrails at every stage:

- **Verification gate.** The plugin won't interpret results until it has seen actual output from your code, not just the code itself.
- **Severity flags.** Fatal problems (like violated assumptions) block progress; serious ones get flagged as caveats; rationalization shortcuts are called out.
- **Method integration.** Each skill knows what comes before it, what comes after, and what to suggest when assumptions fail.

## Installation

Pick your platform of choice below and click to expand the instructions.

<details>
<summary><h3>Claude Code</h3></summary>

Run these commands in the Claude Code prompt:

```bash
# 1. Register the marketplace
/plugin marketplace add RobsonTigre/everyday-causal-skills

# 2. Install the plugin (format: plugin@marketplace)
/plugin install everyday-causal-skills@everyday-causal-skills

# 3. Activate
/reload-plugins
```

To update:

```bash
/plugin marketplace update everyday-causal-skills
/plugin update everyday-causal-skills@everyday-causal-skills
/reload-plugins
```

To auto-update on startup: `/plugin` → **Marketplaces** tab → toggle **auto-update**.

</details>

<details>
<summary><h3>Gemini CLI</h3></summary>

Run from the terminal (not inside an interactive Gemini session):

```bash
gemini extensions install https://github.com/RobsonTigre/everyday-causal-skills
```

When prompted, confirm the security review.

To verify: `gemini extensions list`

To update:

```bash
gemini extensions update everyday-causal-skills
```

</details>

<details>
<summary><h3>GitHub Copilot CLI</h3></summary>

```bash
copilot plugin install RobsonTigre/everyday-causal-skills
```

To verify: `copilot plugin list`

To update: `copilot plugin update everyday-causal-skills`

</details>

<details>
<summary><h3>Codex CLI</h3></summary>

```bash
git clone https://github.com/RobsonTigre/everyday-causal-skills.git
cp -r everyday-causal-skills/skills/* ~/.agents/skills/
```

Then restart Codex.

To update, pull the latest from the clone you made above and re-copy, then restart Codex:

```bash
cd everyday-causal-skills && git pull
cp -r skills/* ~/.agents/skills/
```

</details>

<details>
<summary><h3>Cursor</h3></summary>

```bash
mkdir -p ~/.cursor/plugins/local
git clone https://github.com/RobsonTigre/everyday-causal-skills.git ~/.cursor/plugins/local/everyday-causal-skills
```

Then restart Cursor.

To update, pull the latest and restart Cursor:

```bash
cd ~/.cursor/plugins/local/everyday-causal-skills && git pull
```

</details>

<details>
<summary><h3>Manual install</h3></summary>

If your agent supports the SKILL.md standard but isn't listed above, clone the repo and point your agent at the `skills/` directory:

```bash
git clone https://github.com/RobsonTigre/everyday-causal-skills.git
```

Each skill lives in `skills/<skill-name>/SKILL.md`.

</details>

---

Verify with `/causal-planner`. If it asks about your causal problem, you're set.

## Resources

This plugin helps you think through causal problems step by step, but it does not replace your judgment. AI can make mistakes, especially when interpreting context-specific assumptions. For the reasoning behind each method, consult the book.

- [Everyday Causal Inference: How to Estimate, Test, and Explain Impacts with R and Python](https://www.everydaycausal.com/), by [Robson Tigre](https://www.robsontigre.com/)

### Recommended for Claude Code users

- [superpowers](https://github.com/obra/superpowers): helps the AI think before acting, so it plans and reasons through problems instead of jumping straight into code or answers
- [claude-mem](https://github.com/thedotmack/claude-mem): captures relevant information across sessions and brings it back when needed, giving the AI a working memory

## Roadmap

- [ ] **Causal ML estimators**: incorporate causal ML methods into the existing method skills
- [ ] **`/causal-sensitivity`**: E-values, Rosenbaum bounds, omitted variable bias (Cinelli & Hazlett)
- [ ] **`/causal-mediation`**: direct/indirect effects, natural and controlled mediation
- [ ] **`/causal-news`**: summaries of recent causal inference papers
- [ ] **Ground skills in seminal references**: link each skill to its foundational references with key results and assumptions
- [ ] **Token optimization**: compress SKILL.md files to reduce token cost without losing precision

## Preparing quality evaluations

Release evaluations use Codex CLI signed in with your ChatGPT subscription for both
answers and grading. No Claude subscription or API key is required for this path.
Run `codex login status`, then follow the [evaluation setup](evals/README.md#what-a-measurement-needs).
ChatGPT Codex allowance and rate limits apply; the release uses the explicit model
and reasoning effort in `evals/config.release.yaml`.

Before approving a live quality evaluation, run `python evals/feasibility_report.py`
for an offline advisory report of the 37 Layer 4 cases. It makes no model calls and
does not change evaluation or release decisions. See the [report instructions](evals/README.md#offline-advisory-feasibility-report).

The report also reviews explicit conversation-stage pauses against final-output
grading, considering supplied answers and supported direct or fallback modes.
Unclear relationships remain review notes; the report does not certify feasibility.
