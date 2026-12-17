# Eval History

**Gate change.** The first row whose Notes carry a `[release:vX.Y.Z]` token is
the first measured under the per-criterion L2 rubric gate, where each required
criterion must pass independently at >=4/5 valid runs and an incompletely
answered criterion is reported as UNMEASURED rather than scored over the runs
that happened to answer. Every row above that one was produced under earlier
pass definitions -- a single collapsed rubric mean, and a pass column that did
not gate on the case's declared contract. Those rows are still valid records of
what was measured at the time; they are simply not comparable to the rows below
them, and no trend should be read straight across the boundary.

**L4 Exp changed units at the same boundary.** Every `%` in that column is a mean
of means of means: each case's score averaged its rubric dimensions, each dimension
averaged its questions, and the column averaged that across cases. A question the
skill answered 2 times in 5 was three averages deep by the time it reached this
table, so the column could not move when such a question did. It is now PASS/total
through the same gate the release uses, where each required question must hold at
>=4/5 on its own. A fraction and a percentage in this column are different
measurements, not a better and a worse score.

| Date | Model | L0 Trigger | L1 Acc | L2 Detect | L2 Severity | L3 Runs OK | L3 Est Acc | L4 Exp | L5 Wkfl | Notes |
|------|-------|------------|--------|-----------|-------------|------------|------------|--------|---------|-------|
| 2026-03-31 23:32 | claude-sonnet-4-20250514 | -- | 8/8 | 7/8 | 3/8 | 2/4 | 3/4 | -- | -- | v0.0.1 baseline (pre-fix) |
| 2026-04-01 07:25 | claude-sonnet-4-20250514 | -- | 8/8 | -- | -- | -- | -- | -- | -- | v0.0.1 L1 spot check |
| 2026-04-01 07:23 | claude-sonnet-4-20250514 | -- | -- | -- | -- | 1/1 | 1/1 | -- | -- | v0.0.1 L3 fix verification |
| 2026-04-01 10:19 | claude-sonnet-4-20250514 | -- | 8/8 | 10/12 | 5/12 | 6/6 | 5/6 | -- | -- | v0.1.0 release |
| 2026-04-01 16:07 | claude-sonnet-4-20250514 | -- | 9/10 | 13/15 | 11/15 | 7/9 | 6/9 | 66% | 96% | v0.2.0 -- CLI judge, 59 cases |
| 2026-04-01 21:52 | claude-sonnet-4-20250514 | -- | 8/10 | 14/15 | 9/15 | 8/9 | 7/9 | 58% | 72% | v0.2.1 pending fixes |
| 2026-04-01 23:48 | claude-sonnet-4-20250514 | 50/50 | -- | -- | -- | -- | -- | -- | -- | v0.3.0 L0 trigger evals |
| 2026-04-03 16:20 | claude-sonnet-4-20250514 | — | — | 1/1 | 0/1 | — | — | — | — |  |
| 2026-04-03 16:20 | claude-sonnet-4-20250514 | — | — | 1/1 | 0/1 | — | — | — | — |  |
| 2026-04-03 16:22 | claude-sonnet-4-20250514 | — | 1/1 | — | — | — | — | — | — |  |
| 2026-04-03 18:01 | claude-sonnet-4-20250514 | 50/50 | 9/10 | 13/15 | 7/14 | 9/9 | 6/9 | 64% | 92% | v0.3.1 superpowers alignment validation |
| 2026-04-05 22:34 | claude-sonnet-4-20250514 | 54/54 | 9/11 | 16/19 | 13/17 | 8/11 | 6/11 | 54% | 64% | v0.3.2 post-DAG audit fixes |
| 2026-04-05 22:54 | claude-sonnet-4-20250514 | — | — | 0/1 | 0/1 | — | — | — | — |  |
| 2026-04-05 22:54 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 24% | — |  |
| 2026-04-05 22:56 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 100% | — |  |
| 2026-04-05 22:57 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-04-05 23:18 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-04-05 23:20 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 41% | — |  |
| 2026-04-05 23:22 | claude-sonnet-4-20250514 | — | — | — | — | — | — | — | 100% |  |
| 2026-04-05 23:26 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-04-05 23:28 | claude-sonnet-4-20250514 | — | — | — | — | — | — | — | 100% |  |
| 2026-04-06 08:52 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-04-06 08:53 | claude-sonnet-4-20250514 | — | — | 0/1 | 0/1 | — | — | — | — |  |
| 2026-04-06 08:53 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-04-06 08:53 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-04-06 08:53 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 67% | — |  |
| 2026-04-06 08:59 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-04-06 09:07 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-04-06 09:21 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-05-30 07:18 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-05-30 07:21 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-05-30 07:30 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-05-30 07:38 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-05-30 07:46 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | — | — | — |  |
| 2026-05-30 07:51 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 0/1 | — | — |  |
| 2026-05-30 07:52 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-05-30 07:53 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-05-30 08:35 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | diff-diff GREEN |
| 2026-05-30 08:38 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | diff-diff GREEN |
| 2026-05-30 08:45 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | diff-diff GREEN |
| 2026-05-30 08:50 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | diff-diff GREEN |
| 2026-05-30 08:55 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | diff-diff GREEN |
| 2026-05-30 08:58 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | diff-diff GREEN |
| 2026-05-30 09:07 | claude-sonnet-4-20250514 | — | — | — | — | 0/1 | 1/1 | — | — | regression |
| 2026-05-30 09:22 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — | regression |
| 2026-05-30 09:34 | claude-sonnet-4-20250514 | — | — | 1/1 | 0/1 | — | — | — | — | regression |
| 2026-05-30 09:37 | claude-sonnet-4-20250514 | — | 1/1 | — | — | — | — | — | — | regression |
| 2026-05-30 09:56 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — | 2x2 flake recheck |
| 2026-07-15 08:52 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:52 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:52 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:52 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:53 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:53 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:53 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:53 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 08:54 | claude-sonnet-4-20250514 | 1/1 | — | — | — | — | — | — | — |  |
| 2026-07-15 09:05 | claude-sonnet-4-20250514 | — | — | 0/1 | 0/1 | — | — | — | — |  |
| 2026-07-15 09:09 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 09:11 | claude-sonnet-4-20250514 | — | — | 0/1 | 0/1 | — | — | — | — |  |
| 2026-07-15 09:14 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-07-15 09:18 | claude-sonnet-4-20250514 | — | — | — | — | 1/1 | 1/1 | — | — |  |
| 2026-07-15 09:20 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 17% | — |  |
| 2026-07-15 09:22 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 100% | — |  |
| 2026-07-15 09:23 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 39% | — |  |
| 2026-07-15 09:25 | claude-sonnet-4-20250514 | — | — | — | — | — | — | — | 80% |  |
| 2026-07-15 09:31 | claude-sonnet-4-20250514 | — | — | — | — | — | — | — | 100% |  |
| 2026-07-15 09:32 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 09:32 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 09:33 | claude-sonnet-4-20250514 | — | — | 0/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 09:38 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 09:40 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 10:00 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 10:08 | claude-sonnet-4-20250514 | — | — | 1/1 | 1/1 | — | — | — | — |  |
| 2026-07-15 10:17 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 94% | — |  |
| 2026-07-15 10:21 | claude-sonnet-4-20250514 | — | — | — | — | — | — | 100% | — |  |
| 2026-12-17 09:29 | gpt-6.1-sol | 71/71 | 17/17 | 28/28 | 28/28 | 24/24 | 20/20 | 37/37 | 99% | [release:v0.6.0] sweep sweep-2026-12-17_080800_pid12 · RC 5850b8d14c1a954a07c93ade90291cc18e7b6382 |
