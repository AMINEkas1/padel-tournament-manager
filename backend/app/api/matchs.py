from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
import traceback

from app.database import get_db
from app.models.models import Match, Team
from app.schemas.match import MatchCreate, MatchUpdate, MatchResponse, RankingEntry

router = APIRouter(prefix="/match", tags=["Matchs"])

# -----------------------------
# Helpers: score validation & parsing
# -----------------------------
def validate_score_string(score: str):
    sets = [s.strip() for s in (score or "").split(",") if s.strip()]
    if len(sets) == 0:
        raise ValueError("Le score ne peut pas être vide.")
    if not 2 <= len(sets) <= 3:
        raise ValueError("Le match doit contenir 2 ou 3 sets.")
    for s in sets:
        parts = s.split("-")
        if len(parts) != 2:
            raise ValueError("Chaque set doit être au format X-Y.")
        try:
            x, y = int(parts[0]), int(parts[1])
        except:
            raise ValueError("Les jeux doivent être des entiers.")
        if x == y:
            raise ValueError("Un set ne peut pas se terminer à égalité.")
        winner = max(x, y)
        loser = min(x, y)
        if winner < 6:
            raise ValueError("Le vainqueur d'un set doit avoir au moins 6 jeux.")
        if winner == 7 and loser not in (0, 1, 2, 3, 4, 5, 6):
            raise ValueError("Si un set se termine 7-X, X doit être ≤ 5 ou égal à 6 (tie-break).")

def count_sets_from_score_team1(score_team1: Optional[str]) -> Optional[tuple[int, int]]:
    if not score_team1:
        return None
    sets = [s.strip() for s in score_team1.split(",") if s.strip()]
    t1, t2 = 0, 0
    for s in sets:
        x, y = map(int, s.split("-"))
        if x > y:
            t1 += 1
        else:
            t2 += 1
    return (t1, t2)

# -----------------------------
# Dynamic column resolution
# -----------------------------
def resolve_match_columns():
    cols = list(Match.__table__.columns.keys())
    print("Colonnes Match:", cols)

    # candidates ordered by likelihood
    date_candidates = ["date", "match_date", "scheduled_date", "day"]
    time_candidates = ["time", "match_time", "scheduled_time", "hour"]
    court_candidates = ["court_number", "court", "piste", "field"]

    def pick(candidates):
        for c in candidates:
            if c in cols:
                return c
        return None

    return {
        "date_col": pick(date_candidates),
        "time_col": pick(time_candidates),
        "court_col": pick(court_candidates),
    }

# -----------------------------
# CRUD Matchs
# -----------------------------

@router.post("/matches", response_model=MatchResponse, status_code=status.HTTP_201_CREATED)
def create_match(match: MatchCreate, db: Session = Depends(get_db)):
    if match.team1_id == match.team2_id:
        raise HTTPException(status_code=400, detail="Les deux équipes doivent être différentes.")

    col = resolve_match_columns()
    date_col, time_col, court_col = col["date_col"], col["time_col"], col["court_col"]

    # Conflict check only if columns are known
    if date_col and time_col and court_col:
        try:
            conflict = db.query(Match).filter(
                getattr(Match, date_col) == match.date,
                getattr(Match, time_col) == match.time,
                getattr(Match, court_col) == match.court_number
            ).first()
            if conflict:
                raise HTTPException(status_code=400, detail="Un match est déjà prévu sur cette piste à ce créneau.")
        except Exception as e:
            print("Erreur lors du check de conflit :")
            print(traceback.format_exc())
            # On n’empêche pas la création si le check échoue à cause des colonnes
    else:
        print("Attention: colonnes date/time/court introuvables, check de conflit désactivé.")

    try:
        if match.status == "TERMINE":
            if not match.score_team1 or not match.score_team2:
                raise HTTPException(status_code=400, detail="Les scores sont requis pour un match terminé.")
            validate_score_string(match.score_team1)
            validate_score_string(match.score_team2)
        else:
            if match.score_team1:
                validate_score_string(match.score_team1)
            if match.score_team2:
                validate_score_string(match.score_team2)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Score invalide : {str(e)}")

    try:
        # Build SQLAlchemy object with dynamic mapping
        kwargs = dict(
            team1_id=match.team1_id,
            team2_id=match.team2_id,
            event_id=match.event_id,
            status=match.status,
            score_team1=match.score_team1,
            score_team2=match.score_team2,
        )
        if court_col:
            kwargs[court_col] = match.court_number
        else:
            kwargs["court_number"] = match.court_number  # fallback

        if date_col:
            kwargs[date_col] = match.date
        else:
            kwargs["date"] = match.date  # fallback

        if time_col:
            kwargs[time_col] = match.time
        else:
            kwargs["time"] = match.time  # fallback

        db_match = Match(**kwargs)
        db.add(db_match)
        db.commit()
        db.refresh(db_match)
        return db_match
    except Exception as e:
        db.rollback()
        print("Erreur lors de l'ajout du match :")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Erreur interne : {str(e)}")

@router.put("/matches/{match_id}", response_model=MatchResponse)
def update_match(match_id: int, update: MatchUpdate, db: Session = Depends(get_db)):
    match_obj = db.query(Match).filter(Match.id == match_id).first()
    if not match_obj:
        raise HTTPException(status_code=404, detail="Match introuvable.")

    if match_obj.status != "A_VENIR":
        raise HTTPException(status_code=400, detail="Seuls les matchs à venir peuvent être modifiés.")

    payload = update.dict(exclude_unset=True)

    col = resolve_match_columns()
    date_col, time_col, court_col = col["date_col"], col["time_col"], col["court_col"]

    # Conflict check if all columns available
    if date_col and time_col and court_col and all(k in payload for k in ("date", "time", "court_number")):
        conflict = db.query(Match).filter(
            Match.id != match_id,
            getattr(Match, date_col) == payload["date"],
            getattr(Match, time_col) == payload["time"],
            getattr(Match, court_col) == payload["court_number"]
        ).first()
        if conflict:
            raise HTTPException(status_code=400, detail="Créneau déjà occupé sur cette piste.")

    try:
        if "score_team1" in payload and payload["score_team1"]:
            validate_score_string(payload["score_team1"])
        if "score_team2" in payload and payload["score_team2"]:
            validate_score_string(payload["score_team2"])
        if payload.get("status") == "TERMINE":
            st1 = payload.get("score_team1") or match_obj.score_team1
            st2 = payload.get("score_team2") or match_obj.score_team2
            if not st1 or not st2:
                raise HTTPException(status_code=400, detail="Les scores sont requis pour un match terminé.")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Score invalide : {str(e)}")

    for field, value in payload.items():
        if field == "date" and date_col:
            setattr(match_obj, date_col, value)
        elif field == "time" and time_col:
            setattr(match_obj, time_col, value)
        elif field == "court_number" and court_col:
            setattr(match_obj, court_col, value)
        else:
            setattr(match_obj, field, value)

    db.commit()
    db.refresh(match_obj)
    return match_obj

@router.delete("/matches/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_match(match_id: int, db: Session = Depends(get_db)):
    match_obj = db.query(Match).filter(Match.id == match_id).first()
    if not match_obj:
        raise HTTPException(status_code=404, detail="Match introuvable.")
    if match_obj.status != "A_VENIR":
        raise HTTPException(status_code=400, detail="Seuls les matchs à venir peuvent être supprimés.")

    db.delete(match_obj)
    db.commit()

@router.get("/matches/upcoming", response_model=List[MatchResponse])
def get_upcoming_matches(db: Session = Depends(get_db)):
    col = resolve_match_columns()
    date_col, time_col = col["date_col"], col["time_col"]

    if not date_col or not time_col:
        raise HTTPException(status_code=500, detail="Colonnes date/time introuvables dans le modèle Match.")

    today = datetime.today().date()
    limit_date = today + timedelta(days=30)
    return db.query(Match).filter(
        getattr(Match, date_col) >= today,
        getattr(Match, date_col) <= limit_date,
        Match.status == "A_VENIR"
    ).order_by(getattr(Match, date_col), getattr(Match, time_col)).all()

@router.get("/matches/filter", response_model=List[MatchResponse])
def filter_matches(
    entreprise_id: Optional[int] = None,
    pool_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Match).join(Team, Match.team1_id == Team.id)

    if entreprise_id:
        query = query.filter(Team.company_id == entreprise_id)
    if pool_id:
        query = query.filter(Team.pool_id == pool_id)
    if status:
        query = query.filter(Match.status == status)

    col = resolve_match_columns()
    date_col, time_col = col["date_col"], col["time_col"]
    if date_col and time_col:
        return query.order_by(getattr(Match, date_col), getattr(Match, time_col)).all()
    return query.order_by(Match.id.desc()).all()

@router.get("/matches", response_model=List[MatchResponse])
def get_all_matches(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return db.query(Match).order_by(Match.id.desc()).offset(skip).limit(limit).all()

@router.get("/rankings/{pool_id}", response_model=List[RankingEntry])
def get_pool_ranking(pool_id: int, db: Session = Depends(get_db)):
    teams = db.query(Team).filter(Team.pool_id == pool_id).all()
    matches = db.query(Match)\
        .filter(Match.status == "TERMINE")\
        .filter((Match.team1_id.in_([t.id for t in teams])) | (Match.team2_id.in_([t.id for t in teams])))\
        .all()

    ranking = []

    for team in teams:
        wins = 0
        losses = 0
        sets_for = 0
        sets_against = 0

        for m in matches:
            res = count_sets_from_score_team1(m.score_team1)
            if not res:
                continue
            t1_sets, t2_sets = res

            if m.team1_id == team.id:
                sets_for += t1_sets
                sets_against += t2_sets
                if t1_sets > t2_sets:
                    wins += 1
                else:
                    losses += 1
            elif m.team2_id == team.id:
                sets_for += t2_sets
                sets_against += t1_sets
                if t2_sets > t1_sets:
                    wins += 1
                else:
                    losses += 1

        points = wins * 3
        ranking.append(RankingEntry(
            team_id=team.id,
            team_name=f"{team.player1.first_name} & {team.player2.first_name}",
            wins=wins,
            losses=losses,
            points=points,
            sets_for=sets_for,
            sets_against=sets_against
        ))

    ranking.sort(
        key=lambda r: (-r.points, -r.wins, -(r.sets_for - r.sets_against), r.team_name)
    )
    return ranking
