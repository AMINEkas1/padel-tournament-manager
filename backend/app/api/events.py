from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.database import get_db
# Importez votre logique depuis le nouveau fichier
from app.api.event_logic import get_events_logic 
from app.schemas.event import EventResponse 

# Note: Pas besoin de dépendance d'utilisateur car c'est accessible aux visiteurs
router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=List[EventResponse])
def list_events(
    db: Session = Depends(get_db),
    start_date: Optional[date] = Query(None, description="Date de début (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="Date de fin (YYYY-MM-DD)"),
    month: Optional[str] = Query(None, description="Mois spécifique (YYYY-MM)")
):
  
    events = get_events_logic(db, start_date=start_date, end_date=end_date, month=month)
    return events