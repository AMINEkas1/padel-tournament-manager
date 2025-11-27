# ============================================
# FICHIER : backend/tests/test_pool.py
# ============================================

import pytest
from fastapi import status
from pydantic import ValidationError
from app.schemas.pool import PoolBase, PoolCreate, PoolUpdate, PoolResponse
from app.models.models import Pool, Team, Player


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

def test_poolbase_valid_name():
    """Le nom 'Poule A' est valide"""
    pool = PoolBase(name="Poule A")
    assert pool.name == "Poule A"


def test_poolbase_name_with_spaces():
    """Le nom avec espaces inutiles est accepté et nettoyé"""
    pool = PoolBase(name="  Poule B  ")
    assert pool.name == "Poule B"


def test_poolbase_invalid_name_format():
    """Nom invalide — mauvais format"""
    with pytest.raises(ValidationError):
        PoolBase(name="Pool A")  # mauvais mot
    with pytest.raises(ValidationError):
        PoolBase(name="Poule 12")  # pas une lettre majuscule
    with pytest.raises(ValidationError):
        PoolBase(name="Poule")  # pas de lettre à la fin


def test_poolcreate_too_many_teams():
    """Erreur si plus de 6 équipes"""
    with pytest.raises(ValidationError):
        PoolCreate(name="Poule D", team_ids=[1, 2, 3, 4, 5, 6, 7])


def test_poolcreate_no_teams():
    """Erreur si aucune équipe"""
    with pytest.raises(ValidationError):
        PoolCreate(name="Poule E", team_ids=[])




def test_poolupdate_invalid_team_count():
    """Erreur si trop d'équipes dans la mise à jour"""
    with pytest.raises(ValidationError):
        PoolUpdate(team_ids=[1, 2, 3, 4, 5, 6, 7])


def test_poolresponse_creation():
    """Réponse valide"""
    pool = PoolResponse(id=1, name="Poule F", teams=[10, 11])
    assert pool.id == 1
    assert pool.name == "Poule F"
    assert pool.teams == [10, 11]


# ============================================================================
# API ENDPOINT TESTS - GET /api/v1/pools
# ============================================================================

def test_get_pools_requires_authentication(client):
    """Test que les requêtes non authentifiées sont rejetées"""
    response = client.get("/api/v1/pools")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_pools_returns_empty_list_when_no_pools(client, test_admin):
    """Test qu'une liste vide est retournée quand il n'y a pas de poules"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/pools", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


def test_get_pools_returns_all_pools_with_teams(client, db_session, test_admin):
    """Test que toutes les poules sont retournées avec leurs équipes"""
    # Créer des joueurs
    player1 = Player(first_name="Alice", last_name="A", company="Co1", license_number="L100001")
    player2 = Player(first_name="Bob", last_name="B", company="Co2", license_number="L100002")
    player3 = Player(first_name="Charlie", last_name="C", company="Co3", license_number="L100003")
    player4 = Player(first_name="Diana", last_name="D", company="Co4", license_number="L100004")
    db_session.add_all([player1, player2, player3, player4])
    db_session.commit()

    # Créer des équipes
    team1 = Team(company="Team 1", player1_id=player1.id, player2_id=player2.id)
    team2 = Team(company="Team 2", player1_id=player3.id, player2_id=player4.id)
    db_session.add_all([team1, team2])
    db_session.commit()

    # Créer des poules
    pool1 = Pool(name="Poule A")
    pool2 = Pool(name="Poule B")
    db_session.add_all([pool1, pool2])
    db_session.commit()

    # Associer les équipes aux poules
    pool1.teams.append(team1)
    pool2.teams.append(team2)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/pools", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2
    assert data[0]["name"] == "Poule A"
    assert data[1]["name"] == "Poule B"
    assert len(data[0]["teams"]) == 1
    assert len(data[1]["teams"]) == 1


# ============================================================================
# API ENDPOINT TESTS - GET /api/v1/pools/{pool_id}
# ============================================================================

def test_get_pool_requires_authentication(client, db_session):
    """Test que les requêtes non authentifiées sont rejetées"""
    pool = Pool(name="Poule A")
    db_session.add(pool)
    db_session.commit()

    response = client.get(f"/api/v1/pools/{pool.id}")
    assert response.status_code == status.HTTP_403_FORBIDDEN
    


def test_get_pool_returns_pool_with_teams(client, db_session, test_admin):
    """Test qu'une poule est retournée avec ses équipes"""
    # Créer des joueurs et équipes
    player1 = Player(first_name="Eve", last_name="E", company="Co5", license_number="L200001")
    player2 = Player(first_name="Frank", last_name="F", company="Co6", license_number="L200002")
    db_session.add_all([player1, player2])
    db_session.commit()

    team = Team(company="Team Alpha", player1_id=player1.id, player2_id=player2.id)
    db_session.add(team)
    db_session.commit()

    pool = Pool(name="Poule C")
    db_session.add(pool)
    db_session.commit()

    pool.teams.append(team)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get(f"/api/v1/pools/{pool.id}", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == "Poule C"
    assert len(data["teams"]) == 1


def test_get_pool_not_found(client, test_admin):
    """Test qu'une erreur 404 est retournée pour une poule inexistante"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.get("/api/v1/pools/999", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# API ENDPOINT TESTS - POST /api/v1/pools
# ============================================================================



def test_create_pool_requires_admin_privileges(client, test_user):
    """Test que les utilisateurs non-admin ne peuvent pas créer de poules"""
    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    payload = {"name": "Poule Z", "team_ids": [1, 2, 3, 4, 5, 6]}
    response = client.post("/api/v1/pools", json=payload, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_create_pool_success(client, db_session, test_admin):
    """Test de création réussie d'une poule"""
    # Créer des joueurs et équipes
    player1 = Player(first_name="George", last_name="G", company="Co7", license_number="L300001")
    player2 = Player(first_name="Helen", last_name="H", company="Co8", license_number="L300002")
    player3 = Player(first_name="Ian", last_name="I", company="Co9", license_number="L300003")
    player4 = Player(first_name="Jane", last_name="J", company="Co10", license_number="L300004")
    
    db_session.add_all([player1, player2, player3, player4])
    db_session.commit()

    team1 = Team(company="Team Beta", player1_id=player1.id, player2_id=player2.id)
    team2 = Team(company="Team Gamma", player1_id=player3.id, player2_id=player4.id)
    team3 = Team(company="Team Delta", player1_id=player1.id, player2_id=player4.id)
    team4 = Team(company="Team Epsilon", player1_id=player3.id, player2_id=player2.id)
    team5 = Team(company="Team Zeta", player1_id=player1.id, player2_id=player3.id)
    team6 = Team(company="Team Eta", player1_id=player2.id, player2_id=player4.id)
    db_session.add_all([team1, team2, team3, team4, team5, team6])
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"name": "Poule D", "team_ids": [team1.id, team2.id, team3.id, team4.id, team5.id, team6.id]}

    response = client.post("/api/v1/pools", json=payload, headers=headers)
    data = response.json()
    assert data["name"] == "Poule D"
    assert len(data["teams"]) == 6
    assert response.status_code == status.HTTP_200_OK


def test_create_pool_rejects_duplicate_name(client, db_session, test_admin):
    """Test qu'un nom de poule dupliqué est rejeté"""
    existing_pool = Pool(name="Poule E")
    db_session.add(existing_pool)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"name": "Poule E", "team_ids": [1, 2,3, 4, 5, 6]}

    response = client.post("/api/v1/pools", json=payload, headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "existe déjà" in response.json()["detail"]


def test_create_pool_rejects_nonexistent_teams(client, test_admin):
    """Test que des équipes inexistantes sont rejetées"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"name": "Poule F", "team_ids": [999, 1000, 1001, 1002, 1003, 1004]}

    response = client.post("/api/v1/pools", json=payload, headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    


def test_create_pool_rejects_team_already_in_pool(client, db_session, test_admin):
    """Test qu'une équipe déjà dans une poule ne peut pas être ajoutée à une autre"""
    # Créer joueurs et équipes
    player1 = Player(first_name="Kate", last_name="K", company="Co11", license_number="L400001")
    player2 = Player(first_name="Leo", last_name="L", company="Co12", license_number="L400002")
    db_session.add_all([player1, player2])
    db_session.commit()

    team1 = Team(company="Team Delta", player1_id=player1.id, player2_id=player2.id)
    team2 = Team(company="Team Epsilon", player1_id=player1.id, player2_id=player2.id)
    team3 = Team(company="Team Zeta", player1_id=player1.id, player2_id=player2.id)
    team4 = Team(company="Team Eta", player1_id=player1.id, player2_id=player2.id)
    team5 = Team(company="Team Theta", player1_id=player1.id, player2_id=player2.id)
    team6 = Team(company="Team Iota", player1_id=player1.id, player2_id=player2.id)
    db_session.add_all([team1, team2, team3, team4, team5, team6])
    db_session.commit()
    

    # Créer une poule existante avec cette équipe
    existing_pool = Pool(name="Poule G")
    db_session.add(existing_pool)
    db_session.commit()
    existing_pool.teams.append(team1)
    existing_pool.teams.append(team2)
    existing_pool.teams.append(team3)
    existing_pool.teams.append(team4)
    existing_pool.teams.append(team5)
    existing_pool.teams.append(team6)
    db_session.commit()

    # Essayer de créer une nouvelle poule avec la même équipe
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"name": "Poule H", "team_ids": [team1.id, team2.id, team3.id, team4.id, team5.id, team6.id]}

    response = client.post("/api/v1/pools", json=payload, headers=headers)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert "déjà dans une poule" in response.json()["detail"]


# ============================================================================
# API ENDPOINT TESTS - PUT /api/v1/pools/{pool_id}
# ============================================================================


def test_update_pool_teams_success(client, db_session, test_admin):
    """Test de mise à jour réussie des équipes d'une poule"""
    # Créer joueurs et équipes
    player1 = Player(first_name="Mike", last_name="M", company="Co13", license_number="L500001")
    player2 = Player(first_name="Nina", last_name="N", company="Co14", license_number="L500002")
    player3 = Player(first_name="Oscar", last_name="O", company="Co15", license_number="L500003")
    player4 = Player(first_name="Paula", last_name="P", company="Co16", license_number="L500004")
    db_session.add_all([player1, player2, player3, player4])
    db_session.commit()

    team1 = Team(company="Team Epsilon", player1_id=player1.id, player2_id=player2.id)
    team2 = Team(company="Team Zeta", player1_id=player3.id, player2_id=player4.id)
    team3 = Team(company="Team Eta", player1_id=player1.id, player2_id=player4.id)
    team4 = Team(company="Team Theta", player1_id=player3.id, player2_id=player2.id)
    team5 = Team(company="Team Iota", player1_id=player1.id, player2_id=player3.id)
    team6 = Team(company="Team Kappa", player1_id=player2.id, player2_id=player4.id)
    db_session.add_all([team1, team2, team3, team4, team5, team6])
    db_session.commit()

    pool = Pool(name="Poule O")
    db_session.add(pool)
    db_session.commit()
    pool.teams.append(team1)
    pool.teams.append(team2)
    pool.teams.append(team3)
    pool.teams.append(team4)
    pool.teams.append(team5)
    pool.teams.append(team6)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"team_ids": [team2.id, team3.id, team4.id, team5.id, team6.id, team1.id]}

    response = client.put(f"/api/v1/pools/{pool.id}", json=payload, headers=headers)
    assert response.status_code == status.HTTP_200_OK


def test_update_pool_not_found(client, test_admin):
    """Test qu'une erreur 404 est retournée pour une poule inexistante"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.put("/api/v1/pools/999", json={"name": "Poule B" , "team_ids": [1, 2, 3, 4, 5, 6]}, headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_pool_rejects_duplicate_name(client, db_session, test_admin):
    """Test qu'un nom dupliqué est rejeté lors de la mise à jour"""
    pool1 = Pool(name="Poule P")
    pool2 = Pool(name="Poule Q")
    db_session.add_all([pool1, pool2])
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"name": "Poule P", "team_ids": [1, 2, 3, 4, 5, 6]}

    response = client.put(f"/api/v1/pools/{pool2.id}", json=payload, headers=headers)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert "existe déjà" in response.json()["detail"]


def test_update_pool_rejects_team_already_in_another_pool(client, db_session, test_admin):
    """Test qu'on ne peut pas ajouter une équipe déjà dans une autre poule"""
    # Créer joueurs et équipes
    player1 = Player(first_name="Quinn", last_name="Q", company="Co17", license_number="L600001")
    player2 = Player(first_name="Rita", last_name="R", company="Co18", license_number="L600002")
    db_session.add_all([player1, player2])
    db_session.commit()

    team = Team(company="Team Eta", player1_id=player1.id, player2_id=player2.id)
    team2 = Team(company="Team Kappa", player1_id=player1.id, player2_id=player2.id)
    team3 = Team(company="Team Lambda", player1_id=player1.id, player2_id=player2.id)
    team4 = Team(company="Team Mu", player1_id=player1.id, player2_id=player2.id)
    team5 = Team(company="Team Nu", player1_id=player1.id, player2_id=player2.id)
    team6 = Team(company="Team Xi", player1_id=player1.id, player2_id=player2.id)
    db_session.add_all([team, team2, team3, team4, team5, team6])
    db_session.commit()

    pool1 = Pool(name="Poule R")
    pool2 = Pool(name="Poule S")
    db_session.add_all([pool1, pool2])
    db_session.commit()

    pool1.teams.append(team)
    pool1.teams.append(team2)
    pool1.teams.append(team3)
    pool1.teams.append(team4)
    pool1.teams.append(team5)
    pool1.teams.append(team6)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    payload = {"team_ids": [team.id, team2.id, team3.id, team4.id, team5.id, team6.id]}

    response = client.put(f"/api/v1/pools/{pool2.id}", json=payload, headers=headers)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert "déjà dans une poule" in response.json()["detail"]


# ============================================================================
# API ENDPOINT TESTS - DELETE /api/v1/pools/{pool_id}
# ============================================================================

def test_delete_pool_requires_authentication(client, db_session):
    """Test que les requêtes non authentifiées sont rejetées"""
    pool = Pool(name="Poule T")
    db_session.add(pool)
    db_session.commit()

    response = client.delete(f"/api/v1/pools/{pool.id}")
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_pool_requires_admin_privileges(client, db_session, test_user):
    """Test que les utilisateurs non-admin ne peuvent pas supprimer de poules"""
    pool = Pool(name="Poule U")
    db_session.add(pool)
    db_session.commit()

    headers = _auth_headers(client, "test@example.com", "ValidP@ssw0rd123")
    response = client.delete(f"/api/v1/pools/{pool.id}", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_delete_pool_success(client, db_session, test_admin):
    """Test de suppression réussie d'une poule"""
    pool = Pool(name="Poule V")
    db_session.add(pool)
    db_session.commit()

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/pools/{pool.id}", headers=headers)
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Vérifier que la poule a été supprimée
    remaining = db_session.query(Pool).filter(Pool.id == pool.id).first()
    assert remaining is None


def test_delete_pool_not_found(client, test_admin):
    """Test qu'une erreur 404 est retournée pour une poule inexistante"""
    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete("/api/v1/pools/999", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_pool_with_teams_removes_associations(client, db_session, test_admin):
    """Test que la suppression d'une poule supprime les associations mais pas les équipes"""
    # Créer joueurs et équipe
    player1 = Player(first_name="Sam", last_name="S", company="Co19", license_number="L700001")
    player2 = Player(first_name="Tina", last_name="T", company="Co20", license_number="L700002")
    db_session.add_all([player1, player2])
    db_session.commit()

    team = Team(company="Team Theta", player1_id=player1.id, player2_id=player2.id)
    db_session.add(team)
    db_session.commit()

    pool = Pool(name="Poule W")
    db_session.add(pool)
    db_session.commit()

    pool.teams.append(team)
    db_session.commit()

    team_id = team.id

    headers = _auth_headers(client, "admin@example.com", "AdminP@ssw0rd123")
    response = client.delete(f"/api/v1/pools/{pool.id}", headers=headers)
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Vérifier que l'équipe existe toujours
    remaining_team = db_session.query(Team).filter(Team.id == team_id).first()
    assert remaining_team is not None
    assert remaining_team.company == "Team Theta"