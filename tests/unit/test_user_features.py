from app.config import Settings
from app.main import create_app
from app.schemas.bot import QuestionCreate


def test_question_schema_accepts_more_than_two_choices() -> None:
    question = QuestionCreate(
        prompt="Which books are in the Pentateuch?",
        choices=["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"],
        correct_option=0,
    )

    assert len(question.choices) == 5


def test_user_features_are_exposed_by_the_api() -> None:
    app = create_app(Settings(auto_create_db=False))
    paths = app.openapi()["paths"]

    assert "/api/v1/users/{telegram_id}/commands" in paths
    assert "/api/v1/quizzes" in paths
    assert "/api/v1/quizzes/{quiz_id}/submit-approval" in paths
    assert "/api/v1/quizzes/{quiz_id}/approve" in paths
