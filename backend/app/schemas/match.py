from pydantic import BaseModel
from datetime import datetime, date, time
from typing import Optional, Literal

class MatchCreate(BaseModel):
    team1_id: int
    team2_id: int
    event_id: int
    court_number: int
    date: date
    time: time
    score_team1: Optional[str] = None  # ex: "6-4, 3-6, 7-5"
    score_team2: Optional[str] = None
    status: Literal["A_VENIR", "ANNULE", "TERMINE"] = "A_VENIR"

class MatchUpdate(BaseModel):
    date: Optional[date]
    time: Optional[time]
    court_number: Optional[int]
    score_team1: Optional[str]
    score_team2: Optional[str]
    status: Optional[Literal["A_VENIR", "ANNULE", "TERMINE"]]

class MatchResponse(BaseModel):
    id: int
    team1_id: int
    team2_id: int
    event_id: int
    court_number: int
    date: date
    time: time
    score_team1: Optional[str]
    score_team2: Optional[str]
    status: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        orm_mode = True

class RankingEntry(BaseModel):
    team_id: int
    team_name: str
    wins: int
    losses: int
    points: int
    sets_for: int
    sets_against: int
r