
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, time
from app.schemas.team import TeamResponse 

# Schéma imbriqué pour les joueurs dans l'équipe 
class PlayerInMatch(BaseModel):
    first_name: str
    last_name: str
    company: str
    
    class Config:
        from_attributes = True

# Schéma simplifié pour l'équipe dans le match
# ici une structure pour afficher les joueurs directement
class TeamInMatch(BaseModel):
    id: int
    company: str
    # j'ajoute la liste des deux joueurs pour l'affichage
    player1: PlayerInMatch
    player2: PlayerInMatch
    
    class Config:
        from_attributes = True


class MatchResponse(BaseModel):
    id: int
    court_number: int
    status: str
    score_team1: Optional[str] = None
    score_team2: Optional[str] = None
    
    # Relations 
    team1: TeamInMatch 
    team2: TeamInMatch

    class Config:
        from_attributes = True