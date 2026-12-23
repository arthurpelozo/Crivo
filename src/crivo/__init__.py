"""crivo: grade texts against a rubric, and test the grader against human graders."""
from .rubric import Criterion, Level, Rubric, load_rubric
from .grading import CriterionGrade, Grade, RubricGrader

__all__ = ["Criterion", "Level", "Rubric", "load_rubric", "CriterionGrade", "Grade", "RubricGrader"]
__version__ = "0.3.0"
