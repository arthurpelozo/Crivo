"""What can one school show? The smallest effect on writing that a first implementation could detect, before promising to measure it.

Two ways of drawing lots are compared: whole classes, or students within each class. Power 80%, two-sided test at 5%.
The number of classes and the correlations are assumptions to be replaced by the school's own figures.
"""
import json
from pathlib import Path

from scipy.stats import norm

STUDENTS = 1500            # the school has more than this
CLASSES = 40               # assumption
SHARE_BETWEEN = 0.10       # assumption: share of the variation in essay grades that lies between classes
EXPLAINED = 0.40           # assumption: share of the variation that a first essay, written before the start, explains
REFERENCE = 0.09           # effect in 110 schools of Espirito Santo (Ferman, Lima and Riva, 2021), in standard deviations


def smallest_effect(variance_of_mean_difference: float) -> float:
    return float((norm.ppf(0.975) + norm.ppf(0.80)) * variance_of_mean_difference ** 0.5)


def main():
    per_class, left = STUDENTS / CLASSES, 1 - EXPLAINED
    by_class = smallest_effect(4 / CLASSES * left * (SHARE_BETWEEN + (1 - SHARE_BETWEEN) / per_class))
    by_student = smallest_effect(4 / STUDENTS * left * (1 - SHARE_BETWEEN))
    needed = 4 * left * (SHARE_BETWEEN + (1 - SHARE_BETWEEN) / per_class) * ((norm.ppf(0.975) + norm.ppf(0.80)) / REFERENCE) ** 2
    result = {"assumptions": {"students": STUDENTS, "classes": CLASSES, "share_between_classes": SHARE_BETWEEN, "explained_by_first_essay": EXPLAINED},
              "smallest_effect_sd": {"lots_by_class": round(by_class, 3), "lots_by_student": round(by_student, 3)}, "effect_in_espirito_santo_sd": REFERENCE,
              "classes_needed_for_that_effect": int(needed) + 1}
    (Path(__file__).parent / "results/pilot_power.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
