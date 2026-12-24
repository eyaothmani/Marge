# backend/tests/conftest.py

import pytest

from pdf_summarizer.application.course_mapper import course_from_dict
from pdf_summarizer.domain.entities.course import Course


def visual(kind: str, *labels: str, caption: str = "") -> dict:
    items = [
        {"label": label, "icon": "leaf", "detail": "", "points": ["a", "b"], "value": 1}
        for label in labels
    ]
    return {"type": kind, "items": items, "caption": caption}


@pytest.fixture
def course_data() -> dict:
    return {
        "title": "La photosynthèse",
        "hook": "Pourquoi une plante meurt-elle dans le noir ?",
        "summary": "Les plantes fabriquent leur matière organique grâce à la lumière.",
        "key_points": [{"icon": "leaf", "text": "La photosynthèse a lieu dans les chloroplastes."}],
        "sections": [
            {
                "title": "Le rôle de la lumière",
                "icon": "sun",
                "pages": [1, 2, 99],
                "explanation": "Une plante fabrique sa nourriture.\n\nLe soleil apporte l'énergie.",
                "example": "Une plante placée dans le noir jaunit.",
                "key_terms": [{"term": "Chlorophylle", "definition": "Pigment vert."}],
                "visual": visual("steps", "Lumière", "Énergie", "Glucose"),
                "introduction": "Voyons d'abord la lumière.",
                "beats": [
                    {
                        "point": "La lumière donne l'énergie",
                        "narration": "Tout part du soleil.",
                        "visual": visual("relation", "Soleil", "Feuille"),
                    },
                    {
                        "point": "Le bilan",
                        "narration": "Voici le bilan.",
                        "visual": visual(
                            "formula", "CO₂", caption="6 CO₂ + 6 H₂O → C₆H₁₂O₆ + 6 O₂"
                        ),
                    },
                ],
            },
            {
                "title": "Les échanges de gaz",
                "icon": "wind",
                "pages": [2],
                "explanation": "La plante absorbe du CO₂.",
                "example": "",
                "key_terms": [],
                "visual": visual("compare", "CO₂", "O₂"),
                "introduction": "",
                "beats": [
                    {
                        "point": "CO₂ entre, O₂ sort",
                        "narration": "Regarde les feuilles.",
                        "visual": visual("focus", "Feuille"),
                    }
                ],
            },
        ],
        "quiz": [
            {
                "question": "Où a lieu la photosynthèse ?",
                "options": ["Le noyau", "Les chloroplastes"],
                "answer_index": 1,
                "explanation": "Ils contiennent la chlorophylle.",
            },
            {"question": "?", "options": ["a", "b"], "answer_index": 7, "explanation": ""},
        ],
    }


@pytest.fixture
def course(course_data: dict) -> Course:
    return course_from_dict(course_data, page_count=2)
