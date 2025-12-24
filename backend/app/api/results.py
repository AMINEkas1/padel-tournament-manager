from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models.models import Match, Team, Player
from app.schemas.results import MatchResultResponse, CompanyRankingResponse
from app.api.deps import get_current_user  # dépendance d'authentification

router = APIRouter()

@router.get("/results/my-results", response_model=MatchResultResponse)
def get_my_results(
    db: Session = Depends(get_db),
    current_user: Player = Depends(get_current_user)
):
    # Récupérer l'équipe du joueur
    team = db.query(Team).filter(
        (Team.player1_id == current_user.id) | (Team.player2_id == current_user.id)
    ).first()

    if not team:
        raise HTTPException(status_code=404, detail="Aucune équipe trouvée pour ce joueur.")

    # Récupérer les matchs terminés
    matches = db.query(Match).filter(
        ((Match.team1_id == team.id) | (Match.team2_id == team.id)),
        Match.status == "TERMINE"
    ).order_by(Match.created_at.desc()).all()

    results = []
    wins = 0
    losses = 0

    for match in matches:
        score_str = match.score_team1 if match.team1_id == team.id else match.score_team2
        opponent_score_str = match.score_team2 if match.team1_id == team.id else match.score_team1

        try:
            score = int(score_str.split("-")[0])
            opponent_score = int(opponent_score_str.split("-")[0])
        except (ValueError, AttributeError):
            continue

        result = "VICTOIRE" if score > opponent_score else "DEFAITE"
        if result == "VICTOIRE":
            wins += 1
        else:
            losses += 1

        # Récupérer les adversaires
        opponent_team_id = match.team2_id if match.team1_id == team.id else match.team1_id
        opponent_team = db.query(Team).filter(Team.id == opponent_team_id).first()

        if not opponent_team or not opponent_team.player1 or not opponent_team.player2:
            continue

        opponent_players = [
            opponent_team.player1.full_name(),
            opponent_team.player2.full_name()
        ]
        opponent_company = opponent_team.company_name

        results.append({
            "match_id": match.id,
            "date": match.created_at.date(),
            "opponents": {
                "company": opponent_company,
                "players": opponent_players
            },
            "score": score_str,
            "result": result,
            "court_number": match.court_number
        })

    total_matches = wins + losses
    win_rate = round((wins / total_matches) * 100, 2) if total_matches > 0 else 0.0

    return {
        "results": results,
        "statistics": {
            "total_matches": total_matches,
            "wins": wins,
            "losses": losses,
            "win_rate": win_rate
        }
    }


@router.get("/results/rankings", response_model=CompanyRankingResponse)
def get_company_rankings(db: Session = Depends(get_db)):
    teams = db.query(Team).all()
    matches = db.query(Match).filter(Match.status == "TERMINE").all()

    rankings = []

    for team in teams:
        wins = 0
        losses = 0
        sets_won = 0
        sets_lost = 0
        played = 0

        for match in matches:
            if match.team1_id == team.id or match.team2_id == team.id:
                try:
                    s1_sets = [int(set.split("-")[0]) for set in match.score_team1.split(",")]
                    s2_sets = [int(set.split("-")[0]) for set in match.score_team2.split(",")]
                    s1 = sum(s1_sets)
                    s2 = sum(s2_sets)
                except (ValueError, AttributeError):
                    continue

                played += 1
                if match.team1_id == team.id:
                    sets_won += s1
                    sets_lost += s2
                    if s1 > s2:
                        wins += 1
                    else:
                        losses += 1
                elif match.team2_id == team.id:
                    sets_won += s2
                    sets_lost += s1
                    if s2 > s1:
                        wins += 1
                    else:
                        losses += 1

        points = wins * 3
        rankings.append({
            "company": team.company_name,
            "matches_played": played,
            "wins": wins,
            "losses": losses,
            "points": points,
            "sets_won": sets_won,
            "sets_lost": sets_lost
        })

    # Tri selon les règles
    rankings.sort(key=lambda r: (
        r["points"],
        r["wins"],
        r["sets_won"] - r["sets_lost"],
        r["company"]
    ), reverse=True)

    # Ajouter position
    for i, entry in enumerate(rankings):
        entry["position"] = i + 1

    return {"rankings": rankings}
