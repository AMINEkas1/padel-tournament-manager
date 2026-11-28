import pytest
from datetime import date
from fastapi import status
from pydantic import ValidationError

from app.models.models import Player, Team, User
from app.schemas.player import PlayerCreate, PlayerUpdate, PlayerResponse


def _auth_headers(client, email, password):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == status.HTTP_200_OK
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# SCHEMA VALIDATION TESTS
# ============================================================================

def test_player_create_accepts_valid_names_and_license():
    player = PlayerCreate(
        first_name="Jean-Paul",
        last_name="Dupont",
        company="Padel Club",
        license_number="L123456",
        email="jean.dupont@example.com",
        birth_date=date(1990, 5, 20),
    )

    assert player.first_name == "Jean-Paul"
    assert player.license_number == "L123456"
    assert player.email == "jean.dupont@example.com"
    assert player.birth_date == date(1990, 5, 20)


def test_player_create_rejects_invalid_license_format():
    with pytest.raises(ValidationError) as exc_info:
        PlayerCreate(
            first_name="Marie",
            last_name="Durand",
            company="Padel Club",
            license_number="1234567",
            email="marie.durand@example.com",
        )

    assert "license_number" in str(exc_info.value)


def test_player_create_rejects_invalid_first_name_characters():
    with pytest.raises(ValidationError) as exc_info:
        PlayerCreate(
            first_name="Marie123",
            last_name="Durand",
            company="Padel Club",
            license_number="L765432",
            email="marie.durand@example.com",
        )

    assert "lettres" in str(exc_info.value)


def test_player_update_allows_partial_payload():
    update = PlayerUpdate(photo_url="https://example.com/photo.png")

    assert update.photo_url == "https://example.com/photo.png"
    assert update.model_dump(exclude_none=True) == {"photo_url": "https://example.com/photo.png"}


def test_player_update_rejects_invalid_last_name_characters():
    with pytest.raises(ValidationError) as exc_info:
        PlayerUpdate(last_name="Durand42")

    assert "lettres" in str(exc_info.value)


def test_player_response_from_attributes():
    class PlayerRecord:
        def __init__(self):
            self.id = 1
            self.first_name = "Alice"
            self.last_name = "Martin"
            self.company = "Padel Corp"
            self.license_number = "L999999"
            self.birth_date = date(1988, 7, 14)
            self.photo_url = "https://example.com/alice.png"
            self.has_account = True

    response = PlayerResponse.model_validate(PlayerRecord())

    assert response.id == 1
    assert response.first_name == "Alice"
    assert response.license_number == "L999999"
    assert response.birth_date == date(1988, 7, 14)
    assert response.has_account is True


def test_player_update_validator_reports_covered_branch():
    update = PlayerUpdate(first_name="Maria", last_name="Lopez")
    assert update.first_name == "Maria"
    assert update.last_name == "Lopez"


# ============================================================================
# API ENDPOINT TESTS - GET /api/v1/players
# ============================================================================

def test_get_players_requires_authentication(client):
    """Test that unauthenticated requests are rejected"""
    response = client.get("/api/v1/players")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_players_requires_admin_privileges(client, test_user):
    """Test that non-admin users cannot access player list"""
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.get("/api/v1/players", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "Droits" in response.json()["detail"]


def test_get_players_returns_empty_list_when_no_players(client, test_admin):
    """Test that empty list is returned when no players exist"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/players", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


def test_get_players_returns_sorted_payload_with_has_account_flag(client, db_session, test_admin, test_user):
    """Test that players are sorted by last name and has_account flag is set correctly"""
    player_with_account = Player(
        first_name="Zara",
        last_name="Zulu",
        company="Padel Plus",
        license_number="L200001",
        user_id=test_user.id,
    )
    player_without_account = Player(
        first_name="Alice",
        last_name="Alpha",
        company="Padel Start",
        license_number="L200002",
    )
    db_session.add_all([player_with_account, player_without_account])
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/players", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2
    assert [player["last_name"] for player in data] == ["Alpha", "Zulu"]
    assert data[0]["has_account"] is False
    assert data[1]["has_account"] is True


# ============================================================================
# API ENDPOINT TESTS - GET /api/v1/players/{player_id}
# ============================================================================

def test_get_player_requires_authentication(client, db_session):
    """Test that unauthenticated requests are rejected"""
    player = Player(
        first_name="Test",
        last_name="Player",
        company="Test Co",
        license_number="L100001",
    )
    db_session.add(player)
    db_session.commit()
    
    response = client.get(f"/api/v1/players/{player.id}")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_player_returns_data_for_authenticated_user(client, db_session, test_user):
    """Test that authenticated users can retrieve player details"""
    player = Player(
        first_name="Nina",
        last_name="Novak",
        company="Padel Hub",
        license_number="L300003",
        birth_date=date(1985, 3, 2),
    )
    db_session.add(player)
    db_session.commit()

    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.get(f"/api/v1/players/{player.id}", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "Nina"
    assert data["birth_date"] == "1985-03-02"
    assert data["has_account"] is False


def test_get_player_not_found(client, test_user):
    """Test that 404 is returned for non-existent player"""
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.get("/api/v1/players/999", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# API ENDPOINT TESTS - POST /api/v1/players
# ============================================================================

def test_create_player_requires_authentication(client):
    """Test that unauthenticated requests are rejected"""
    payload = {
        "first_name": "Test",
        "last_name": "User",
        "company": "Test Co",
        "license_number": "L999999",
        "email": "test@example.com",
    }
    response = client.post("/api/v1/players", json=payload)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_create_player_requires_admin_privileges(client, test_user):
    """Test that non-admin users cannot create players"""
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    payload = {
        "first_name": "Test",
        "last_name": "User",
        "company": "Test Co",
        "license_number": "L999999",
        "email": "test@example.com",
    }
    response = client.post("/api/v1/players", json=payload, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_create_player_success(client, test_admin):
    """Test successful player creation"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {
        "first_name": "Paul",
        "last_name": "Martin",
        "company": "Padel Corp",
        "license_number": "L400004",
        "email": "paul.martin@example.com",
        "birth_date": "1992-01-15",
    }

    response = client.post("/api/v1/players", json=payload, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["first_name"] == "Paul"
    assert data["license_number"] == "L400004"
    assert data["has_account"] is False


def test_create_player_rejects_duplicate_license(client, db_session, test_admin):
    """Test that duplicate license numbers are rejected"""
    existing_player = Player(
        first_name="Duo",
        last_name="License",
        company="Padel Duo",
        license_number="L500005",
    )
    db_session.add(existing_player)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {
        "first_name": "Copy",
        "last_name": "Cat",
        "company": "Padel Copy",
        "license_number": "L500005",
        "email": "copy.cat@example.com",
    }

    response = client.post("/api/v1/players", json=payload, headers=headers)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert "licence" in response.json()["detail"]


def test_create_player_links_to_existing_user_by_email(client, db_session, test_admin):
    """Test that player is linked to user when email matches"""
    # Create a user without a player
    new_user = User(
        email="newuser@example.com",
        hashed_password="hashed_password_here",
        is_admin=False,
    )
    db_session.add(new_user)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {
        "first_name": "Linked",
        "last_name": "User",
        "company": "Padel Link",
        "license_number": "L600006",
        "email": "newuser@example.com",
    }

    response = client.post("/api/v1/players", json=payload, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["has_account"] is True
    assert data["email"] == "newuser@example.com"


# ============================================================================
# API ENDPOINT TESTS - PUT /api/v1/players/{player_id}
# ============================================================================

def test_update_player_requires_authentication(client, db_session):
    """Test that unauthenticated requests are rejected"""
    player = Player(
        first_name="Test",
        last_name="Player",
        company="Test Co",
        license_number="L100001",
    )
    db_session.add(player)
    db_session.commit()
    
    response = client.put(f"/api/v1/players/{player.id}", json={"first_name": "Updated"})
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_update_player_requires_admin_privileges(client, db_session, test_user):
    """Test that non-admin users cannot update players"""
    player = Player(
        first_name="Test",
        last_name="Player",
        company="Test Co",
        license_number="L100001",
    )
    db_session.add(player)
    db_session.commit()
    
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.put(f"/api/v1/players/{player.id}", json={"first_name": "Updated"}, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_update_player_success(client, db_session, test_admin):
    """Test successful player update"""
    player = Player(
        first_name="Linda",
        last_name="Lopez",
        company="Padel Old",
        license_number="L600006",
    )
    db_session.add(player)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {
        "first_name": "Lina",
        "company": "Padel New",
        "photo_url": "https://example.com/lina.png",
    }

    response = client.put(f"/api/v1/players/{player.id}", json=payload, headers=headers)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "Lina"
    assert data["company"] == "Padel New"
    assert data["photo_url"] == "https://example.com/lina.png"


def test_update_player_not_found_returns_404(client, test_admin):
    """Test that 404 is returned when updating non-existent player"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put("/api/v1/players/123", json={"first_name": "Ghost"}, headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND




# ============================================================================
# API ENDPOINT TESTS - DELETE /api/v1/players/{player_id}
# ============================================================================

def test_delete_player_requires_authentication(client, db_session):
    """Test that unauthenticated requests are rejected"""
    player = Player(
        first_name="Test",
        last_name="Player",
        company="Test Co",
        license_number="L100001",
    )
    db_session.add(player)
    db_session.commit()
    
    response = client.delete(f"/api/v1/players/{player.id}")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_player_requires_admin_privileges(client, db_session, test_user):
    """Test that non-admin users cannot delete players"""
    player = Player(
        first_name="Test",
        last_name="Player",
        company="Test Co",
        license_number="L100001",
    )
    db_session.add(player)
    db_session.commit()
    
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.delete(f"/api/v1/players/{player.id}", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_player_not_found_returns_404(client, test_admin):
    """Test that 404 is returned when deleting non-existent player"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete("/api/v1/players/999", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_player_blocked_when_in_team(client, db_session, test_admin):
    """Test that players in teams cannot be deleted"""
    player1 = Player(
        first_name="Ivy",
        last_name="Iota",
        company="Padel Team",
        license_number="L700007",
    )
    player2 = Player(
        first_name="Omar",
        last_name="Omega",
        company="Padel Team",
        license_number="L700008",
    )
    db_session.add_all([player1, player2])
    db_session.commit()

    team = Team(company="Champions", player1_id=player1.id, player2_id=player2.id)
    db_session.add(team)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/players/{player1.id}", headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "équipe" in response.json()["detail"]


def test_delete_player_succeeds_when_not_in_team(client, db_session, test_admin):
    """Test successful player deletion"""
    player = Player(
        first_name="Solo",
        last_name="Player",
        company="Padel Solo",
        license_number="L800009",
    )
    db_session.add(player)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/players/{player.id}", headers=headers)
    assert response.status_code == status.HTTP_204_NO_CONTENT
    remaining = db_session.query(Player).filter(Player.id == player.id).first()
    assert remaining is None


def test_delete_player_with_linked_user_account(client, db_session, test_admin):
    """Test that player with linked user account can be deleted if not in team"""
    # Create user and linked player
    user = User(
        email="linked@example.com",
        hashed_password="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    db_session.commit()
    
    player = Player(
        first_name="Linked",
        last_name="Account",
        company="Padel Link",
        license_number="L900010",
        user_id=user.id,
    )
    db_session.add(player)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/players/{player.id}", headers=headers)
    assert response.status_code == status.HTTP_204_NO_CONTENT