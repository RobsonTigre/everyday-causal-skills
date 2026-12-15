"""Add a simulated pre-scholarship placebo to the original sharp RDD exercise."""
import csv
from pathlib import Path
from random import Random

if __name__ == "__main__":
    data = Path(__file__).parent
    rng = Random(2030)
    with (data / "rdd_sharp_l3.csv").open() as source:
        rows = csv.reader(source)
        with (data / "rdd_sharp_baseline_l3.csv").open("w", newline="") as output:
            writer = csv.writer(output, lineterminator="\n")
            writer.writerow([*next(rows), "prior_grade"])
            for row in rows:
                # Draw independently of the running variable, assignment and outcome.
                writer.writerow([*row, round(4 * rng.betavariate(6, 3), 2)])
