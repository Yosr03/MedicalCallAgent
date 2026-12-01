
import pytest

from src.exam_matching.ambiguity_guard import detect_ambiguity


@pytest.mark.parametrize("phrase,expected", [
    ("Je ne veux pas une IRM du genou droit",
     "Négation détectée"),
    ("Je crois que c'est une radio du genou droit",
     "Incertitude détectée"),
    ("Je veux une IRM du genou droit",
     None),
    ("Je voulais une IRM gauche, finalement droit",
     "Correction ou opposition à clarifier"),
    ("Je veux une radio du genou droit, pas gauche",
     "Correction ou opposition à clarifier"),
    ("Je souhaite une mammographie bilatérale",
     None),
])
def test_detect_ambiguity(phrase, expected):
    assert detect_ambiguity(phrase) == expected
