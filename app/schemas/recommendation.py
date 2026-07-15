from pydantic import BaseModel


class RecommendationRead(BaseModel):
    id: int
    title: str
    author: str
    publication_year: int
    final_score: float | None = None
