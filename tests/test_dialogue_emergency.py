
from src.orchestration.dialogue_manager import DialogueManager


def test_emergency_blocks_exam_selection():
    dialogue = DialogueManager()

    assert dialogue.check_emergency(
        "J'ai une douleur thoracique"
    ) is True

    result = {
        "status": "matched",
        "exam": {
            "exam_id": "EX004",
            "exam_name": "Scanner thoracique",
        },
        "laterality": None,
    }

    accepted = dialogue.set_exam(
        "Je veux un scanner thoracique",
        result,
    )

    assert accepted is False
    assert dialogue.get_state().stage == "human_transfer_required"
    assert dialogue.get_state().exam == {}


def test_emergency_blocks_confirmation():
    dialogue = DialogueManager()

    dialogue.check_emergency(
        "J'ai une douleur thoracique"
    )

    assert dialogue.confirm_exam() is False
    assert dialogue.get_state().confirmed is False
    assert dialogue.get_state().stage == "human_transfer_required"


def test_normal_exam_can_be_confirmed():
    dialogue = DialogueManager()

    result = {
        "status": "matched",
        "exam": {
            "exam_id": "EX004",
            "exam_name": "Scanner thoracique",
        },
        "laterality": None,
    }

    assert dialogue.set_exam(
        "Je veux un scanner thoracique",
        result,
    ) is True

    assert dialogue.confirm_exam() is True
    assert dialogue.get_state().stage == "exam_confirmed"
