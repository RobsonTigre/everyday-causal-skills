🇺🇸  **English** | [🇧🇷  Português (BR)](README.pt-BR.md)

# everyday-causal-skills

<p align="center">
  <img src="assets/cover/cover.gif" alt="everyday-causal-skills" width="100%" />
</p>

If you know the business problem but need methodological guidance, the plugin helps you design and conduct a credible causal analysis.

If you already know the methodology, the plugin helps you implement, verify and communicate your analysis in R or Python.

Suppose your conversion rate rose 12% the week you launched a new checkout. That alone doesn't tell you whether the new checkout "worked." Holiday traffic or a competitor's price increase could have raised conversion even if you'd kept the old checkout.

This causal inference plugin is a companion to [Everyday Causal Inference](https://www.everydaycausal.com/). It guides your AI coding agent through the steps I follow to choose a method that fits the data, check its assumptions, write the code and test how well the results hold up.

**Works with:** Claude Code · Gemini CLI · GitHub Copilot CLI · Codex CLI · Cursor

[Installation instructions](#installation)

## How the plugin works

You can start at any step and use each skill on its own. For example, if you've already estimated the effect of the new checkout on conversion, you can go straight to step 4 and give that estimate to `/causal-roi`.

1. **Plan the analysis.** Define the effect you want to measure and see what comparison your data allow you to make.
2. **Choose and apply a method.** The plugin helps you choose a method that fits your data, explains when it applies and writes the code in R or Python.
3. **Assess the results.** Investigate what else could explain the result and check whether other ways of analyzing the data lead to the same conclusion.
4. **Estimate the financial impact if relevant.** Use the estimated effect to assess whether the benefits outweigh the costs and calculate the return on investment (ROI).
5. **Communicate the results.** Write a report explaining what you found, the limitations of the analysis and how they affect the decision.

## Examples

### Did the loyalty program increase repeat purchases?

Your company launched a loyalty program in 12 of its 50 stores. If repeat purchases were already rising in those stores, how would you tell whether the program made a difference? You start by asking the plugin to help you choose a method.

> **You:** `/causal-planner` We launched a loyalty program in 12 stores three months ago. The other 38 stores didn't get it yet. I want to know if repeat purchases increased because of the program.

The plugin asks how far back your records go, how the 12 stores were selected and what outcome you're tracking. Based on your answers, it recommends difference-in-differences. You have data from before and after the launch, so you can compare the change in repeat purchases in the 12 stores with the change in the other 38.

> **You:** `/causal-did` I have weekly repeat purchase rates for all 50 stores going back 18 months.

The skill checks whether the treated and untreated stores were following similar trends before the program launched — the key assumption that makes the method work. It writes the code in R or Python to estimate the effect, runs placebo and robustness checks and flags problems that could make the estimate unreliable.

Once you have the estimate, `/causal-auditor` asks what else could explain the difference. For instance, could the way the 12 stores were selected have biased the result? You get a list of potential problems to address before presenting your findings.

### How long should the checkout A/B test run?

This time, you've already chosen a method. Your team wants to test a new checkout page before making it available to everyone, so you can go straight to the experiment design.

> **You:** `/causal-experiments` We redesigned our checkout page and want to A/B test if it increases conversion. How long should we run the experiment?

The plugin asks for your current conversion rate, how many visitors you get each week and the smallest increase in conversion that would make the redesign worthwhile. From your answers, it calculates the sample size and tells you how many weeks the test needs to run to detect that difference reliably.

The plugin raises two questions about the design. Should you randomly assign a checkout version to each visitor or to each session? How should you handle visitors who see both versions during the test?

> **You:** We can randomize by visitor using a cookie. What about users who abandon and come back?

It walks you through those edge cases, writes the analysis code in R or Python, and builds in the checks you'll need: balance diagnostics to make sure the groups are comparable, and a pre-registered analysis plan so you're not fishing for results after the fact.

By the time you launch the test, the analysis is already written. When the data comes in, you run the code and get the answer.

## Installation

Select your platform to see the instructions. If it isn't listed, see **Manual install**.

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

Run both commands below to update the plugin. The first updates your local copy of the repository and the second copies the skills to the folder Codex uses. Then restart Codex.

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

Run the command below to update the plugin. When it finishes, restart Cursor.

```bash
cd ~/.cursor/plugins/local/everyday-causal-skills && git pull
```

</details>

<details>
<summary><h3>Manual install</h3></summary>

If your agent isn't listed above and supports the SKILL.md standard, clone the repository. Then configure your agent to use the `skills/` directory.

```bash
git clone https://github.com/RobsonTigre/everyday-causal-skills.git
```

Each skill lives in `skills/<skill-name>/SKILL.md`.

</details>

---

Run `/causal-planner` in your agent. If the agent asks what causal question you want to answer, the installation worked.

## Skills

<p align="center">
  <img src="assets/flowchart.png" alt="everyday-causal-skills workflow" width="100%" />
</p>

| Skill | Purpose |
|---|---|
| `/causal-planner` | Describe a causal question in plain language and get a method recommendation with an analysis plan |
| `/causal-dag` | Map causal relationships, identify sets of variables to adjust for and see which variables to avoid controlling for |
| `/causal-experiments` | Design and analyze randomized controlled trials (RCTs) and A/B tests, assess statistical power and check randomization and group balance |
| `/causal-did` | Use difference-in-differences to estimate effects. The skill supports staggered adoption, two-way fixed effects (TWFE) and event studies |
| `/causal-iv` | Estimate effects with instrumental variables using two-stage least squares (2SLS), check for weak instruments and assess the exclusion restriction |
| `/causal-rdd` | Apply sharp or fuzzy regression discontinuity, choose the bandwidth and test for manipulation at the cutoff |
| `/causal-sc` | Build a synthetic control, assign weights to donor units, check the fit before treatment and run placebo tests |
| `/causal-matching` | Use propensity score matching, inverse probability weighting (IPW) or doubly robust estimators and check covariate balance |
| `/causal-hte` | Use Causal Forest and double machine learning (DML) to estimate how treatment effects vary. Use policytree to learn treatment rules (policy learning) |
| `/causal-timeseries` | Analyze interrupted time series and use CausalImpact. The skill checks the fit on held-out data and stops if the pre-treatment placebo test fails |
| `/causal-auditor` | Investigate five types of problems that can undermine the validity of a completed analysis |
| `/causal-roi` | Calculate incremental ROI and the break-even point from the estimated causal effect. Review each adjustment to the projection and see whether the skill recommends proceeding and on what scale |
| `/causal-report` | Compile your analysis into a structured report — business, academic, or hybrid mode — with tables, figures, and method summaries |
| `/causal-exercises` | Practice with simulated data where the true effect is known and get feedback on your approach |

<details>
<summary>You must be able to justify every arrow you include in a causal diagram (DAG) and every arrow you leave out.</summary>

The diagram you build with `/causal-dag` represents your *assumptions* about causal relationships. Drawing the diagram doesn't establish those relationships as facts or validate your causal model.

A skill like `/causal-did` takes a well-defined estimand (the effect you want to estimate) and generates correct code to estimate it. In that case, what counts as "correct" is clear. With `/causal-dag`, deciding what counts as "correct" is much harder. The AI can help you organize what you know into a formal graph, but it can't supply the subject matter expertise that makes the graph credible.

</details>

<a name="how-roi-translation-works"></a>
<details>
<summary>How do you use an estimated effect to decide whether to invest?</summary>

`/causal-roi` compares the financial value of the estimated effect with the cost of the investment and calculates the break-even point. The recommendation can be to roll out the project to everyone, introduce it in stages, limit the rollout or stop the project.

1. **Start with an effect estimate.** The skill reads the estimate saved by a method skill, or you can provide it in the conversation. It never estimates the effect itself. It won't activate for ordinary accounting ROI, stock returns or real estate calculations.
2. **Check what the estimate measures.** Before calculating the financial impact, the skill checks whether you estimated the effect on profit or revenue, for what unit and over what period. It also checks which costs are already included and which population the estimate applies to. For example, if the effect applies only to compliers, the skill never multiplies it by the total number of users.
3. **Provide the financial inputs.** The skill never invents values for decay rates, discount rates, adoption over time, margins or costs. These come from your data or your finance team. For missing inputs, you can approve a clearly labeled range for sensitivity analysis. If an input has neither a source nor an approved range, the skill withholds its recommendation. Everything is computed by a generated R/Python script you can inspect and re-run — never conversational arithmetic.
4. **Review the recommendation.** You get a one-page summary (`roi.md`) and a machine-readable file (`roi-results.csv`). The summary shows each adjustment from the initial projection to the final figure, the ROI range, the break-even point from the same calculation, the recommendation and the assumptions behind it.

</details>

<a name="how-reporting-works"></a>
<details>
<summary>What do you need to prepare a report?</summary>

In the last step of the workflow, `/causal-report` uses the files saved by the other skills to prepare a structured report. It brings together the plan, implementation notes, audit findings, financial impact and analysis code.

1. **You don't have to use every skill.** The skill works best after the full workflow (planner → method → auditor → roi). If you ran the analysis outside the plugin or used only some skills, it asks you for the missing information. It never calculates ROI on its own. All monetary figures come from `/causal-roi` or from you.
2. **You can start without a project folder.** The skill creates one if it doesn't exist. You don't need to run `/causal-planner` first.
3. **Choose one of three modes when you start the report.** Business uses plain language and focuses on what to do next. Academic uses formal notation and includes full tables. Hybrid combines accessible language with methodological rigor.

To generate figures, the skill tries to run the plotting code from your analysis in your R or Python environment. If a package is missing or the code fails, the skill includes the code in the report and offers to help you set up the environment.

</details>

<a name="how-it-works"></a>

## What the plugin checks and what you need to judge

The workflow at the start of this guide takes you from planning the analysis to reporting the results. Each method skill has five stages of its own. You set up the analysis, examine the assumptions, implement the method, test how well the results hold up and interpret them.

The plugin runs checks at each stage.

- **Is it enough to share the code?** No. Before interpreting the results, the plugin needs to see the output from running your code.
- **Can the analysis continue?** Fatal problems (like violated assumptions) block progress. The plugin flags serious problems as caveats. It also challenges weak justifications for ignoring a problem or skipping a check.
- **What if an assumption doesn't hold?** Each skill takes into account what comes before and after it in the workflow and suggests how to proceed.

**You decide whether the assumptions are plausible in your case.** The plugin helps you think them through, but AI can misjudge how they apply to your situation.

## Resources

For the reasoning behind each method, consult the book.

- [Everyday Causal Inference: How to Estimate, Test, and Explain Impacts with R and Python](https://www.everydaycausal.com/), by [Robson Tigre](https://www.robsontigre.com/)
- [AI evaluations (evals)](evals/) — Test cases and instructions for checking the quality of AI-generated responses.

## Roadmap

The plan includes three new skills and improvements to the existing ones.

- [ ] Incorporate **causal machine learning (ML) estimators** into the existing method skills.
- [ ] Add **`/causal-sensitivity`** to assess whether an unmeasured factor could change the conclusion. Include E-values, Rosenbaum bounds and the Cinelli & Hazlett approach to omitted variable bias.
- [ ] Add **`/causal-mediation`** to examine how much of an effect passes through an intermediate variable. Include direct and indirect effects, along with natural and controlled mediation.
- [ ] Add **`/causal-news`** to summarize recent papers on causal inference.
- [ ] Link each skill to its **foundational references** and highlight their main results and assumptions.
- [ ] **Reduce token costs** by shortening the instructions in SKILL.md files without losing precision.
