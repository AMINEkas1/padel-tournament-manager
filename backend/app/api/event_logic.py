
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from app.models.models import Event, Match, Team, Player 
from typing import List, Optional
from datetime import date

def get_events_logic(
    db: Session, 
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    month: Optional[str] = None # Format YYYY-MM
) -> List[Event]:
    """
    Récupère les événements avec leurs matchs, équipes et joueurs, en appliquant les filtres.
    """
    query = db.query(Event).options(
        # Charger les relations imbriquées (Eager loading pour la performance)
        joinedload(Event.matches)
        .joinedload(Match.team1).joinedload(Team.player1),
        joinedload(Event.matches)
        .joinedload(Match.team1).joinedload(Team.player2),
        joinedload(Event.matches)
        .joinedload(Match.team2).joinedload(Team.player1),
        joinedload(Event.matches)
        .joinedload(Match.team2).joinedload(Team.player2),
    )
    
    # --- Logique de Filtrage ---
    if start_date:
        query = query.filter(Event.event_date >= start_date)
    
    if end_date:
        query = query.filter(Event.event_date <= end_date)
        
    if month:
        # Filtrer par mois (utilisé par la vue calendrier)
        month_filter = func.strftime('%Y-%m', Event.event_date) == month
        query = query.filter(month_filter)

    # Trier par date puis heure
    query = query.order_by(Event.event_date, Event.event_time)
    
    return query.all()