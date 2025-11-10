# ============================================
# FICHIER : backend/tests/conftest.py
# ============================================

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.models.models import User
from app.core.security import get_password_hash
from app.models.models import Player, Team, Pool, Event, Match 
from datetime import date, time, timedelta


# Base de données de test en mémoire
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def test_db():
    """Crée une base de données de test"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db_session(test_db):
    """Fournit une session de base de données pour les tests"""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture(scope="function")
def client(db_session):
    """Client de test FastAPI"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture
def test_user(db_session):
    """Crée un utilisateur de test"""
    user = User(
        email="test@example.com",
        password_hash=get_password_hash("ValidP@ssw0rd123"),
        role="JOUEUR",
        is_active=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture
def test_admin(db_session):
    """Crée un administrateur de test"""
    admin = User(
        email="admin@example.com",
        password_hash=get_password_hash("AdminP@ssw0rd123"),
        role="ADMINISTRATEUR",
        is_active=True
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin

@pytest.fixture
def setup_event_data(db_session):
    """
    Crée les données minimales nécessaires pour tester GET /events :
    Joueurs -> Équipes -> Événement -> Match.
    """
    # 1. CRÉATION DES JOUEURS
    player_j1 = Player(
        first_name="Jean", last_name="Dupont", company="TechCorp", 
        license_number="L100001", birth_date=date(1990, 1, 1)
    )
    player_j2 = Player(
        first_name="Alice", last_name="Martin", company="TechCorp", 
        license_number="L100002", birth_date=date(1992, 5, 5)
    )
    player_j3 = Player(
        first_name="Bob", last_name="Durand", company="InnovLtd", 
        license_number="L200001", birth_date=date(1985, 12, 1)
    )
    player_j4 = Player(
        first_name="Clara", last_name="Petit", company="InnovLtd", 
        license_number="L200002", birth_date=date(1995, 8, 8)
    )
    db_session.add_all([player_j1, player_j2, player_j3, player_j4])
    db_session.flush() # Pour obtenir les IDs

    # 2. CRÉATION DES ÉQUIPES
    team_t1 = Team(company="TechCorp", player1_id=player_j1.id, player2_id=player_j2.id)
    team_t2 = Team(company="InnovLtd", player1_id=player_j3.id, player2_id=player_j4.id)
    db_session.add_all([team_t1, team_t2])
    db_session.flush()

    # 3. CRÉATION DES ÉVÉNEMENTS
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    # Événement 1: Ce mois-ci (pour le test de filtre 'month')
    event_e1 = Event(event_date=today, event_time=time(19, 30))
    # Événement 2: Un autre événement (pour le test du décompte)
    event_e2 = Event(event_date=tomorrow, event_time=time(20, 0))
    db_session.add_all([event_e1, event_e2])
    db_session.flush()

    # 4. CRÉATION DES MATCHS
    match_m1 = Match(
        event_id=event_e1.id, team1_id=team_t1.id, team2_id=team_t2.id, 
        court_number=1, status="A_VENIR"
    )
    match_m2 = Match(
        event_id=event_e2.id, team1_id=team_t1.id, team2_id=team_t2.id, 
        court_number=5, status="A_VENIR"
    )
    db_session.add_all([match_m1, match_m2])
    
    db_session.commit()
    return {
        "event1": event_e1, 
        "team1": team_t1, 
        "team2": team_t2,
        "player_id_1": player_j1.id
    }