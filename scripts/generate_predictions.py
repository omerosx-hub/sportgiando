import json
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

API_KEY = os.environ.get("API_SPORTS_KEY", "")

FOOTBALL_LEAGUES = {
    135: {"name": "Serie A", "code": "I1"},
    39:  {"name": "Premier League", "code": "E0"},
    78:  {"name": "Bundesliga", "code": "D1"}
}

BASKETBALL_LEAGUES = {
    12: {"name": "NBA", "seasons": ["2026-2027", "2025-2026", "2024-2025"]},
    13: {"name": "WNBA", "seasons": ["2026", "2025", "2024"]}
}

TEAM_MAPPING = {
    "AC Milan": "Milan", "Inter": "Inter", "AS Roma": "Roma", "SS Lazio": "Lazio",
    "Juventus": "Juventus", "SSC Napoli": "Napoli", "Atalanta": "Atalanta",
    "Fiorentina": "Fiorentina", "Bologna": "Bologna", "Torino": "Torino",
    "Udinese": "Udinese", "Genoa": "Genoa", "Cagliari": "Cagliari",
    "Hellas Verona": "Verona", "Empoli": "Empoli", "Lecce": "Lecce",
    "Parma": "Parma", "Como": "Como", "Venezia": "Venezia", "Monza": "Monza",
    "Cremonese": "Cremonese", "Pisa": "Pisa", "Sassuolo": "Sassuolo",
    "Manchester United": "Man United", "Manchester City": "Man City",
    "Newcastle": "Newcastle", "Tottenham": "Tottenham", "Arsenal": "Arsenal",
    "Liverpool": "Liverpool", "Chelsea": "Chelsea", "Aston Villa": "Aston Villa",
    "West Ham": "West Ham", "Brighton": "Brighton", "Wolves": "Wolves",
    "Crystal Palace": "Crystal Palace", "Fulham": "Fulham", "Brentford": "Brentford",
    "Everton": "Everton", "Nottingham Forest": "Nott'm Forest", "Bournemouth": "Bournemouth",
    "Leicester": "Leicester", "Southampton": "Southampton", "Ipswich": "Ipswich",
    "Leeds": "Leeds", "Burnley": "Burnley", "Sunderland": "Sunderland",
    "Bayern Munich": "Bayern Munich", "FC Bayern München": "Bayern Munich",
    "Borussia Dortmund": "Dortmund", "RB Leipzig": "RB Leipzig",
    "Bayer Leverkusen": "Leverkusen", "Eintracht Frankfurt": "Ein Frankfurt",
    "VfB Stuttgart": "Stuttgart", "Borussia Monchengladbach": "M'gladbach",
    "VfL Wolfsburg": "Wolfsburg", "SC Freiburg": "Freiburg", "1899 Hoffenheim": "Hoffenheim",
    "FSV Mainz 05": "Mainz", "FC Augsburg": "Augsburg", "Werder Bremen": "Werder Bremen",
    "Union Berlin": "Union Berlin", "VfL Bochum": "Bochum", "FC St. Pauli": "St Pauli",
    "Holstein Kiel": "Holstein Kiel", "1. FC Heidenheim": "Heidenheim",
    "FC Koln": "FC Koln", "Hamburger SV": "Hamburg"
}

def normalize_team(name):
    return TEAM_MAPPING.get(name, name)

def load_historical_football(code):
    seasons = ["2627", "2526", "2425"]
    weights = [0.50, 0.30, 0.20]
    dfs = []
    domain = "https://" + "www.football-data.co.uk" + "/mmz4281"
    for idx, s in enumerate(seasons):
        url = f"{domain}/{s}/{code}.csv"
        try:
            df = pd.read_csv(url, encoding='latin1')
            cols = ['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR']
            df = df[[c for c in cols if c in df.columns]].dropna()
            if not df.empty:
                df['Weight'] = weights[idx]
                dfs.append(df)
        except Exception as e:
            print(f"CSV non disponibile {code} {s}: {e}")
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def get_football_predictions(start_date, end_date):
    results = []
    if not API_KEY:
        print("ERRORE: API_SPORTS_KEY mancante!")
        return results

    headers = {"x-apisports-key": API_KEY}
    host = "https://" + "v3.football.api-sports.io"

    for league_id, info in FOOTBALL_LEAGUES.items():
        df = load_historical_football(info["code"])
        if df.empty:
            continue

        avg_hg = np.average(df['FTHG'], weights=df['Weight'])
        avg_ag = np.average(df['FTAG'], weights=df['Weight'])

        url = f"{host}/fixtures?league={league_id}&season=2026&from={start_date}&to={end_date}"
        try:
            resp = requests.get(url, headers=headers).json()
            fixtures = resp.get("response", [])
            print(f"Calcio {info['name']}: trovate {len(fixtures)} partite API")
        except Exception as e:
            print(f"Errore API Calcio {info['name']}: {e}")
            continue

        for fix in fixtures:
            raw_home = fix["teams"]["home"]["name"]
            raw_away = fix["teams"]["away"]["name"]
            home = normalize_team(raw_home)
            away = normalize_team(raw_away)
            raw_dt = fix["fixture"]["date"]
            match_date = f"{raw_dt[8:10]}/{raw_dt[5:7]} {raw_dt[11:16]}"

            if home not in df['HomeTeam'].values or away not in df['AwayTeam'].values:
                print(f"Squadra mancante nel CSV: {home} vs {away}")
                continue

            h_games = df[df['HomeTeam'] == home]
            a_games = df[df['AwayTeam'] == away]

            h_att = np.average(h_games['FTHG'], weights=h_games['Weight']) / avg_hg
            h_def = np.average(h_games['FTAG'], weights=h_games['Weight']) / avg_ag
            a_att = np.average(a_games['FTAG'], weights=a_games['Weight']) / avg_ag
            a_def = np.average(a_games['FTHG'], weights=a_games['Weight']) / avg_hg

            exp_hg = h_att * a_def * avg_hg
            exp_ag = a_att * h_def * avg_ag

            p1, px, p2 = 0, 0, 0
            for i in range(8):
                for j in range(8):
                    p = poisson.pmf(i, exp_hg) * poisson.pmf(j, exp_ag)
                    if i > j: p1 += p
                    elif i == j: px += p
                    else: p2 += p

            exp_corners = (np.average(h_games['HC'] + h_games['AC'], weights=h_games['Weight']) +
                           np.average(a_games['HC'] + a_games['AC'], weights=a_games['Weight'])) / 2
            
            h_cards = h_games['HY'] + h_games['AY'] + (h_games['HR'] + h_games['AR']) * 2
            a_cards = a_games['HY'] + a_games['AY'] + (a_games['HR'] + a_games['AR']) * 2
            exp_cards = (np.average(h_cards, weights=h_games['Weight']) +
                         np.average(a_cards, weights=a_games['Weight'])) / 2

            results.append({
                "sport": "Calcio",
                "league": info["name"],
                "sort_key": raw_dt,
                "time": match_date,
                "home": raw_home,
                "away": raw_away,
                "predicted_score": f"{round(exp_hg)} - {round(exp_ag)}",
                "expected_goals": f"xG Attesi: {exp_hg:.2f} - {exp_ag:.2f}",
                "probs": {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)},
                "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
                "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
            })
    return results
def get_basketball_predictions(dates_list):
    results = []
    if not API_KEY:
        return results

    headers = {"x-apisports-key": API_KEY}
    host = "https://" + "v1.basketball.api-sports.io"
    team_cache = {}

    for league_id, info in BASKETBALL_LEAGUES.items():
        current_season = info["seasons"][0]
        for d_str in dates_list:
            url = f"{host}/games?league={league_id}&season={current_season}&date={d_str}"
            try:
                resp = requests.get(url, headers=headers).json()
                games = resp.get("response", [])
            except Exception as e:
                print(f"Errore API Basket {info['name']}: {e}")
                continue

            for g in games:
                home_id = g["teams"]["home"]["id"]
                away_id = g["teams"]["away"]["id"]
                home_name = g["teams"]["home"]["name"]
                away_name = g["teams"]["away"]["name"]
                raw_dt = g["date"]
                match_date = f"{d_str[8:10]}/{d_str[5:7]} {g['time']}"

                for t_id in [home_id, away_id]:
                    if (league_id, t_id) not in team_cache:
                        stats_seasons = {}
                        for season in info["seasons"]:
                            try:
                                st = requests.get(f"{host}/statistics?league={league_id}&season={season}&team={t_id}", headers=headers).json().get("response", {})
                                stats_seasons[season] = {
                                    "hf": float(st["points"]["for"]["average"]["home"]),
                                    "ha": float(st["points"]["against"]["average"]["home"]),
                                    "af": float(st["points"]["for"]["average"]["away"]),
                                    "aa": float(st["points"]["against"]["average"]["away"])
                                }
                            except:
                                continue
                        team_cache[(league_id, t_id)] = stats_seasons

                h_for, h_ag, a_for, a_ag = [], [], [], []
                weights = [0.50, 0.30, 0.20]
                valid_weights = []

                for idx, season in enumerate(info["seasons"]):
                    h_st = team_cache[(league_id, home_id)].get(season)
                    a_st = team_cache[(league_id, away_id)].get(season)
                    if h_st and a_st:
                        h_for.append(h_st["hf"])
                        h_ag.append(h_st["ha"])
                        a_for.append(a_st["af"])
                        a_ag.append(a_st["aa"])
                        valid_weights.append(weights[idx])

                if not valid_weights:
                    continue

                exp_home_pts = (np.average(h_for, weights=valid_weights) + np.average(a_ag, weights=valid_weights)) / 2
                exp_away_pts = (np.average(a_for, weights=valid_weights) + np.average(h_ag, weights=valid_weights)) / 2
                diff = exp_home_pts - exp_away_pts
                prob_1 = round(100 / (1 + np.exp(-0.15 * diff)))
                prob_2 = 100 - prob_1

                results.append({
                    "sport": "Basket",
                    "league": info["name"],
                    "sort_key": raw_dt,
                    "time": match_date,
                    "home": home_name,
                    "away": away_name,
                    "predicted_score": f"{round(exp_home_pts)} - {round(exp_away_pts)}",
                    "expected_goals": f"Totale Punti: {exp_home_pts + exp_away_pts:.1f}",
                    "probs": {"1": prob_1, "X": 0, "2": prob_2},
                    "corners": f"Media Casa/Trasf: {exp_home_pts:.0f}/{exp_away_pts:.0f}",
                    "cards": f"Handicap: {home_name[:3].upper()} {-diff:+.1f}"
                })
    return results

def main():
    now = datetime.now()
    start_date = now.strftime("%Y-%m-%d")
    end_date = (now + timedelta(days=7)).strftime("%Y-%m-%d")
    dates_list = [(now + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(8)]

    print(f"Elaborazione partite dal {start_date} al {end_date} (7 giorni)...")

    all_predictions = get_football_predictions(start_date, end_date) + get_basketball_predictions(dates_list)
    all_predictions.sort(key=lambda x: x["sort_key"])

    output = {
        "last_update": now.strftime("%d/%m/%Y %H:%M"),
        "date_range": f"{now.strftime('%d/%m')} - {(now + timedelta(days=7)).strftime('%d/%m')}",
        "matches": all_predictions
    }

    os.makedirs("data", exist_ok=True)
    with open("data/pronostici.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)
    print(f"Completato! Trovate e ordinate {len(all_predictions)} partite nei prossimi 7 giorni.")

if __name__ == "__main__":
    main()

