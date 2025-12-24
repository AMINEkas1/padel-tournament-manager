from pydantic import BaseModel
from typing import List
from datetime import date

# ✅ Informations sur les adversaires
class OpponentInfo(BaseModel):
    company: str
    players: List[str]

# ✅ Résultat d’un match individuel
class MatchResult(BaseModel):
    match_id: int
    date: date   # format ISO (YYYY-MM-DD), plus robuste que str
    opponents: OpponentInfo
    score: str
    result: str  # "VICTOIRE" ou "DEFAITE"
    court_number: int

# ✅ Statistiques globales d’un joueur
class ResultStatistics(BaseModel):
    total_matches: int
    wins: int
    losses: int
    win_rate: float

# ✅ Réponse pour /results/my-results
class MatchResultResponse(BaseModel):
    results: List[MatchResult]
    statistics: ResultStatistics

    class Config:
        from_attributes = True  # ⚠️ Pydantic v2 (remplace orm_mode)

# ✅ Classement d’une entreprise
class CompanyRankingEntry(BaseModel):
    position: int
    company: str
    matches_played: int
    wins: int
    losses: int
    points: int
    sets_won: int
    sets_lost: int

# ✅ Réponse pour /results/rankings
class CompanyRankingResponse(BaseModel):
    rankings: List[CompanyRankingEntry]

    class Config:
        from_attributes = True
