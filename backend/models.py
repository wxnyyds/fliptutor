
from pydantic import BaseModel
from typing import List, Optional

class LectureIn(BaseModel):
    user_id: int
    topic: str
    lecture: str

class QAIn(BaseModel):
    user_id: int
    topic: str
    lecture_id: int
    answers: List[str]

class RegisterIn(BaseModel):
    username: str
    password: str

class LoginIn(BaseModel):
    username: str
    password: str

class SimilarQuery(BaseModel):
    q: str
    k: int = 5
    user_id: int
    topic: Optional[str] = None
