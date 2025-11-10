from pydantic import BaseModel
from typing import Optional, List
from datetime import date, time
from app.schemas.match import MatchResponse # Importez le schéma de match créé ci-dessus

class EventResponse(BaseModel):
    id: int
    event_date: date
    event_time: time
    
    # La liste des matchs contenus dans cet événement
    matches: List[MatchResponse]

    class Config:
        from_attributes = True