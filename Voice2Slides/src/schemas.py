from pydantic import BaseModel, Field
from typing import List

class Slide(BaseModel):
    title: str = Field(min_length=3)
    bullets: List[str] = Field(min_items=1)
    notes: str

class Deck(BaseModel):
    topic: str
    slides: List[Slide] = Field(min_items=5)
