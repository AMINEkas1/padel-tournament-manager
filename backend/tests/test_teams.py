# ============================================
# FILE : backend/tests/test_teams.py
# ============================================

import pytest
from datetime import date, time
from fastapi import status
from pydantic import ValidationError

from app.models.models import Player, Team, Pool, Event, Match
from app.schemas.team import TeamCreate, TeamUpdate, TeamResponse


def _auth_headers(client, email, password):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == status.HTTP_200_OK
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_player(db_session, idx, company="Team Co"):
    player = Player(
        first_name=f"First{idx}",
        last_name=f"Last{idx}",
        company=company,
        license_number=f"L{idx:06d}",
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)
    return player


def _create_team(db_session, player1, player2, pool=None):
    team = Team(
        company=player1.company,
        player1_id=player1.id,
        player2_id=player2.id,
        pool_id=pool.id if pool else None,
    )
    db_session.add(team)
    db_session.commit()
    db_session.refresh(team)
    return team


def _create_event(db_session):
    event = Event(event_date=date.today(), event_time=time(10, 0))
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


# ============================================================================
# SCHEMA VALIDATION TESTS
# ============================================================================


def test_team_create_accepts_distinct_players():
    team = TeamCreate(player1_id=1, player2_id=2, pool_id=3)
    assert team.player1_id == 1
    assert team.player2_id == 2
    assert team.pool_id == 3


def test_team_create_rejects_duplicate_player_ids():
    with pytest.raises(ValidationError):
        TeamCreate(player1_id=5, player2_id=5, pool_id=None)


def test_team_update_allows_partial_payload():
    update = TeamUpdate(pool_id=10)
    assert update.pool_id == 10
    assert update.model_dump(exclude_none=True) == {"pool_id": 10}


def test_team_response_model_from_attributes():
    class DummyPlayer:
        def __init__(self, pid, first, last):
            self.id = pid
            self.first_name = first
            self.last_name = last

    class DummyPool:
        def __init__(self, pid, name):
            self.id = pid
            self.name = name

    class DummyTeam:
        def __init__(self):
            self.id = 99
            self.company = "Example Corp"
            self.player1 = DummyPlayer(1, "Alice", "Anderson")
            self.player2 = DummyPlayer(2, "Bob", "Brown")
            self.pool = DummyPool(7, "Poule X")

    team = TeamResponse.model_validate(DummyTeam())
    assert team.id == 99
    assert team.company == "Example Corp"
    assert team.player1.first_name == "Alice"
    assert team.player2.last_name == "Brown"
    assert team.pool.name == "Poule X"


# ============================================================================
# API ENDPOINT TESTS - GET /api/v1/teams
# ============================================================================


def test_get_teams_requires_authentication(client):
    response = client.get("/api/v1/teams")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_teams_requires_admin_privileges(client, test_user):
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.get("/api/v1/teams", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "Droits" in response.json()["detail"]


def test_get_teams_returns_empty_list(client, test_admin):
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/teams", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


def test_get_teams_returns_list_with_nested_relations(client, db_session, test_admin):
    pool = Pool(name="Poule A")
    db_session.add(pool)
    db_session.commit()
    db_session.refresh(pool)

    player1 = _create_player(db_session, 1, company="Acme Corp")
    player2 = _create_player(db_session, 2, company="Acme Corp")
    _create_team(db_session, player1, player2, pool=pool)

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/teams", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["company"] == "Acme Corp"
    assert data[0]["player1"]["first_name"] == "First1"
    assert data[0]["player2"]["last_name"] == "Last2"
    assert data[0]["pool"]["id"] == pool.id
    assert data[0]["pool"]["name"] == "Poule A"


# ============================================================================
# API ENDPOINT TESTS - GET /api/v1/teams/{team_id}
# ============================================================================


def test_get_team_requires_authentication(client, db_session):
    player1 = _create_player(db_session, 3)
    player2 = _create_player(db_session, 4)
    team = _create_team(db_session, player1, player2)

    response = client.get(f"/api/v1/teams/{team.id}")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_team_returns_data_for_authenticated_user(client, db_session, test_user):
    player1 = _create_player(db_session, 5)
    player2 = _create_player(db_session, 6)
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.get(f"/api/v1/teams/{team.id}", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["company"] == "Team Co"
    assert data["player1"]["first_name"] == "First5"
    assert data["player2"]["last_name"] == "Last6"
    assert data["pool"] is None


def test_get_team_not_found(client, test_admin):
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/teams/999", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# API ENDPOINT TESTS - POST /api/v1/teams
# ============================================================================


def test_create_team_requires_authentication(client):
    payload = {"player1_id": 1, "player2_id": 2}
    response = client.post("/api/v1/teams", json=payload)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_create_team_requires_admin_privileges(client, test_user):
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    payload = {"player1_id": 1, "player2_id": 2}
    response = client.post("/api/v1/teams", json=payload, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_create_team_requires_existing_players(client, test_admin):
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"player1_id": 101, "player2_id": 202}
    response = client.post("/api/v1/teams", json=payload, headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "joueurs" in response.json()["detail"]


def test_create_team_enforces_same_company(client, db_session, test_admin):
    player1 = _create_player(db_session, 7, company="Blue Corp")
    player2 = _create_player(db_session, 8, company="Red Corp")

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"player1_id": player1.id, "player2_id": player2.id}
    response = client.post("/api/v1/teams", json=payload, headers=headers)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "entreprise" in response.json()["detail"]


def test_create_team_blocks_player_already_in_team(client, db_session, test_admin):
    player1 = _create_player(db_session, 9, company="Alpha Corp")
    player2 = _create_player(db_session, 10, company="Alpha Corp")
    player3 = _create_player(db_session, 11, company="Alpha Corp")
    _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"player1_id": player1.id, "player2_id": player3.id}
    response = client.post("/api/v1/teams", json=payload, headers=headers)

    assert response.status_code == status.HTTP_409_CONFLICT
    assert str(player1.id) in response.json()["detail"]


def test_create_team_rejects_unknown_pool(client, db_session, test_admin):
    player1 = _create_player(db_session, 12, company="Gamma Corp")
    player2 = _create_player(db_session, 13, company="Gamma Corp")

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"player1_id": player1.id, "player2_id": player2.id, "pool_id": 555}
    response = client.post("/api/v1/teams", json=payload, headers=headers)

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "Poule" in response.json()["detail"]


def test_create_team_rejects_full_pool(client, db_session, test_admin):
    pool = Pool(name="Poule Full")
    db_session.add(pool)
    db_session.commit()
    db_session.refresh(pool)

    for i in range(6):
        player1 = _create_player(db_session, 20 + i * 2, company="Full Corp")
        player2 = _create_player(db_session, 21 + i * 2, company="Full Corp")
        _create_team(db_session, player1, player2, pool=pool)

    new_player1 = _create_player(db_session, 100, company="Full Corp")
    new_player2 = _create_player(db_session, 101, company="Full Corp")

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"player1_id": new_player1.id, "player2_id": new_player2.id, "pool_id": pool.id}

    response = client.post("/api/v1/teams", json=payload, headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "poule" in response.json()["detail"].lower()


def test_create_team_success_sets_company_and_pool(client, db_session, test_admin):
    pool = Pool(name="Poule Success")
    db_session.add(pool)
    db_session.commit()
    db_session.refresh(pool)

    player1 = _create_player(db_session, 30, company="Success Corp")
    player2 = _create_player(db_session, 31, company="Success Corp")

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"player1_id": player1.id, "player2_id": player2.id, "pool_id": pool.id}
    response = client.post("/api/v1/teams", json=payload, headers=headers)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["company"] == "Success Corp"
    assert data["player1"]["id"] == player1.id
    assert data["player2"]["id"] == player2.id
    assert data["pool"]["id"] == pool.id


# ============================================================================
# API ENDPOINT TESTS - PUT /api/v1/teams/{team_id}
# ============================================================================


def test_update_team_requires_authentication(client, db_session):
    player1 = _create_player(db_session, 40)
    player2 = _create_player(db_session, 41)
    team = _create_team(db_session, player1, player2)

    response = client.put(f"/api/v1/teams/{team.id}", json={"pool_id": None})
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_update_team_requires_admin_privileges(client, db_session, test_user):
    player1 = _create_player(db_session, 42)
    player2 = _create_player(db_session, 43)
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.put(f"/api/v1/teams/{team.id}", json={"pool_id": None}, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_update_team_not_found_returns_404(client, test_admin):
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put("/api/v1/teams/9999", json={"pool_id": None}, headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_team_rejects_when_match_played(client, db_session, test_admin):
    player1 = _create_player(db_session, 44, company="Match Corp")
    player2 = _create_player(db_session, 45, company="Match Corp")
    opponent1 = _create_player(db_session, 46, company="Match Corp")
    opponent2 = _create_player(db_session, 47, company="Match Corp")

    team = _create_team(db_session, player1, player2)
    opponent = _create_team(db_session, opponent1, opponent2)
    event = _create_event(db_session)

    match = Match(
        event_id=event.id,
        team1_id=team.id,
        team2_id=opponent.id,
        court_number=1,
        status="A_VENIR",
    )
    db_session.add(match)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put(f"/api/v1/teams/{team.id}", json={"pool_id": None}, headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "match" in response.json()["detail"].lower()


def test_update_team_rejects_unknown_pool(client, db_session, test_admin):
    player1 = _create_player(db_session, 48)
    player2 = _create_player(db_session, 49)
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put(f"/api/v1/teams/{team.id}", json={"pool_id": 777}, headers=headers)

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "Poule" in response.json()["detail"]


def test_update_team_rejects_full_pool(client, db_session, test_admin):
    pool_full = Pool(name="Poule Packed")
    db_session.add(pool_full)
    db_session.commit()
    db_session.refresh(pool_full)

    for i in range(6):
        p1 = _create_player(db_session, 60 + i * 2, company="Packed Corp")
        p2 = _create_player(db_session, 61 + i * 2, company="Packed Corp")
        _create_team(db_session, p1, p2, pool=pool_full)

    player1 = _create_player(db_session, 80, company="Packed Corp")
    player2 = _create_player(db_session, 81, company="Packed Corp")
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put(
        f"/api/v1/teams/{team.id}",
        json={"pool_id": pool_full.id},
        headers=headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "poule" in response.json()["detail"].lower()


def test_update_team_successfully_assigns_pool(client, db_session, test_admin):
    pool = Pool(name="Poule Open")
    db_session.add(pool)
    db_session.commit()
    db_session.refresh(pool)

    player1 = _create_player(db_session, 82, company="Open Corp")
    player2 = _create_player(db_session, 83, company="Open Corp")
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put(f"/api/v1/teams/{team.id}", json={"pool_id": pool.id}, headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["pool"]["id"] == pool.id
    assert data["pool"]["name"] == "Poule Open"


# ============================================================================
# API ENDPOINT TESTS - DELETE /api/v1/teams/{team_id}
# ============================================================================


def test_delete_team_requires_authentication(client, db_session):
    player1 = _create_player(db_session, 90)
    player2 = _create_player(db_session, 91)
    team = _create_team(db_session, player1, player2)

    response = client.delete(f"/api/v1/teams/{team.id}")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_team_requires_admin_privileges(client, db_session, test_user):
    player1 = _create_player(db_session, 92)
    player2 = _create_player(db_session, 93)
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.delete(f"/api/v1/teams/{team.id}", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_team_not_found(client, test_admin):
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete("/api/v1/teams/12345", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_team_rejects_when_match_played(client, db_session, test_admin):
    player1 = _create_player(db_session, 94, company="Delete Corp")
    player2 = _create_player(db_session, 95, company="Delete Corp")
    opponent1 = _create_player(db_session, 96, company="Delete Corp")
    opponent2 = _create_player(db_session, 97, company="Delete Corp")

    team = _create_team(db_session, player1, player2)
    opponent = _create_team(db_session, opponent1, opponent2)
    event = _create_event(db_session)

    match = Match(
        event_id=event.id,
        team1_id=team.id,
        team2_id=opponent.id,
        court_number=2,
        status="A_VENIR",
    )
    db_session.add(match)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/teams/{team.id}", headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "match" in response.json()["detail"].lower()


def test_delete_team_success(client, db_session, test_admin):
    player1 = _create_player(db_session, 98)
    player2 = _create_player(db_session, 99)
    team = _create_team(db_session, player1, player2)

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/teams/{team.id}", headers=headers)

    assert response.status_code == status.HTTP_204_NO_CONTENT
    remaining = db_session.query(Team).filter(Team.id == team.id).first()
    assert remaining is None
