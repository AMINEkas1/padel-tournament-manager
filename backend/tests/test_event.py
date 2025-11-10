# FICHIER : tests/test_event.py

import pytest
from fastapi.testclient import TestClient
from app.main import app 
from datetime import date, timedelta
from app.api.event_logic import get_events_logic
from sqlalchemy.orm import Session 

# Initialisation du client de test FastAPI
client = TestClient(app)

# =================================================================
# TESTS DE LA LOGIQUE METIER (get_events_logic)
# Ces tests utilisent la fixture db_session pour la requête et setup_event_data pour les données.
# =================================================================

def test_logic_get_all_events(db_session: Session, setup_event_data): 
    """Vérifie que la fonction logique retourne tous les événements créés (au moins 1)."""

    events = get_events_logic(db_session)
    
    assert len(events) > 0, "La liste des événements ne devrait pas être vide."
    
    assert events[0].matches, "Les matchs devraient être chargés via joinedload."
    assert events[0].matches[0].team1.player1.first_name, "Les détails des joueurs devraient être chargés."


def test_logic_filter_by_month(db_session: Session, setup_event_data):
    """Vérifie le filtre par paramètre 'month' (YYYY-MM)."""
    
    target_month = date.today().strftime("%Y-%m")
    
    events = get_events_logic(db_session, month=target_month)
    
    # Il devrait y avoir au moins un événement
    assert len(events) >= 1
    
    # Vérifie que tous les événements retournés appartiennent bien au mois filtré
    for event in events:
        assert event.event_date.strftime("%Y-%m") == target_month


def test_logic_filter_by_past_month_returns_empty(db_session):
    """Vérifie que le filtre retourne une liste vide pour un mois passé sans données."""
    
    past_month = (date.today().replace(day=1) - timedelta(days=30)).strftime("%Y-%m")
    
    events = get_events_logic(db_session, month=past_month)
    
    assert len(events) == 0, "Aucun événement ne devrait être trouvé dans ce mois passé."


# =================================================================
# TESTS D'INTEGRATION (API Route /api/v1/events)
# =================================================================

def test_api_get_events_is_public(client):
    """Vérifie que la route GET /events est accessible sans authentification (Visiteur)."""
    # Le client est utilisé pour l'appel HTTP. Les données sont insérées par d'autres tests.
    response = client.get("/api/v1/events")
    
    assert response.status_code == 200, "La route devrait être accessible au statut 200 (publique)."
    data = response.json()
    assert isinstance(data, list)


def test_api_get_events_response_structure(client, setup_event_data): # Signature OK
    """Vérifie le format JSON de la réponse (Pydantic Schema)."""
    # Le client de test exécute l'appel HTTP. setup_event_data insère les données.
    response = client.get("/api/v1/events")
    data = response.json()
    
    # L'assertion len(data) > 0 devrait maintenant réussir car setup_event_data est demandé
    assert len(data) > 0
    event = data[0]
    
    # Vérification des champs de l'événement
    assert "event_date" in event
    assert "event_time" in event
    assert "matches" in event
    
    # Vérification de l'imbrication des matchs
    match = event["matches"][0]
    assert "court_number" in match
    assert "team1" in match
    
    # Vérification de l'imbrication des équipes/joueurs
    assert "company" in match["team1"]
    assert "player1" in match["team1"]
    assert "first_name" in match["team1"]["player1"]