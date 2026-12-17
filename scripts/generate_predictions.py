import json
import os
from datetime import datetime
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

API_KEY = os.environ.get("API_SPORTS_KEY", "")

# ID Campionati su API-Sports
FOOTBALL_LEAGUES = {
    135: {"name": "Serie A", "code": "I1"},
    39:  {"name": "Premier League", "code": "E0"},
    78:  {"name": "Bundesliga", "code": "D1"}
}

BASKETBALL_LEAGUES = {
    12: {"name": "NBA", "seasons": ["2026-2027", "2025-2026", "2024-2025"]},
    13: {"name": "WNBA", "seasons": ["2026", "2025", "2024"]}
}

# Mappatura nomi squadre (API-Sports -> Football-Data CSV)
TEAM_MAPPING = {
    "AC Milan": "Milan", "Inter": "Inter", "AS Roma": "Roma", "SS Lazio": "Lazio",
    "Juventus": "Juventus", "SSC Napoli": "Napoli", "Atalanta": "Atalanta",
    "Fiorentina": "Fiorentina", "Bologna": "Bologna", "Torino": "Torino",
    "Udinese": "Udinese", "Genoa": "Genoa", "Cagliari": "Cagliari",
    "Hellas Verona": "Verona", "Empoli": "Empoli", "Lecce": "Lecce",
    "Parma": "Parma", "Como": "Como", "Venezia": "Venezia", "Monza": "Monza",
    "Manchester United": "Man United", "Manchester City": "Man City",
    "Newcastle": "Newcastle", "Tottenham": "Tottenham", "Arsenal": "Arsenal",
    "Liverpool": "Liverpool", "Chelsea": "Chelsea", "Aston Villa": "Aston Villa",
    "West Ham": "West Ham", "Brighton": "Brighton", "Wolves": "Wolves",
    "Crystal Palace": "Crystal Palace", "Fulham": "Fulham", "Brentford": "Brentford",
    "Everton": "Everton", "Nottingham Forest": "Nott'm Forest", "Bournemouth": "Bournemouth",
    "Leicester": "Leicester", "Southampton": "Southampton", "Ipswich": "Ipswich",
    "Bayern Munich": "Bayern Munich", "FC Bayern München": "Bayern Munich",
    "Borussia Dortmund": "Dortmund", "RB Leipzig": "RB Leipzig",
    "Bayer Leverkusen": "Leverkusen", "Eintracht Frankfurt": "Ein Frankfurt",
    "VfB Stuttgart": "Stuttgart", "Borussia Monchengladbach": "M'gladbach",
    "VfL Wolfsburg": "Wolfsburg", "SC Freiburg": "Freiburg", "1899 Hoffenheim": "Hoffenheim",
    "FSV Mainz 05": "Mainz", "FC Augsburg": "Augsburg", "Werder Bremen": "Werder Bremen",
    "Union Berlin": "Union Berlin", "VfL Bochum": "Bochum", "FC St. Pauli": "St Pauli",
    "Holstein Kiel": "Holstein Kiel", "1. FC Heidenheim": "Heidenheim"
}

def normalize_team(name):
    return TEAM_MAPPING.get(name, name)

def load_historical_football(code):
    seasons = ["2627", "2526", "2425"]
    weights = [0.50, 0.30, 0.20]
    dfs = []
    for idx, s in enumerate(seasons):
        url = f"https://football-data.co.uk{s}/{code}.csv"
        try:
            df = pd.read_csv(url, encoding='latin1')
            cols = ['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR']
            df = df[[c for c in cols if c in df.columns]].dropna()
            if not df.empty:
                df['Weight'] = weights[idx]
                dfs.append(df)
        except Exception as e:
            print(f"CSV non disponibile per {code} {s}: {e}")
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def get_football_predictions(today_str):
    results = []
    if not API_KEY:
        print("Manca API_SPORTS_KEY!")
        return results

    headers = {"x-apisports-key": API_KEY}
    
    for league_id, info in FOOTBALL_LEAGUES.items():
        # 1. Scarica partite di oggi da API-Sports
        url = f"https://api-sports.io{league_id}&season=2026&date={today_str}"
        try:
            resp = requests.get(url, headers=headers).json()
            fixtures = resp.get("response", [])
        except Exception as e:
            print(f"Errore API Calcio {info['name']}: {e}")
            continue

        if not fixtures:
            continue

        # 2. Carica storico 3 anni
        df = load_historical_football(info["code"])
        if df.empty:
            continue

        avg_hg = np.average(df['FTHG'], weights=df['Weight'])
        avg_ag = np.average(df['FTAG'], weights=df['Weight'])

        for fix in fixtures:
            raw_home = fix["teams"]["home"]["name"]
            raw_away = fix["teams"]["away"]["name"]
            home = normalize_team(raw_home)
            away = normalize_team(raw_away)
            match_time = fix["fixture"]["date"][11:16]

            if home not in df['HomeTeam'].values or away not in df['AwayTeam'].values:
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
                "time": match_time,
                "home": raw_home,
                "away": raw_away,
                "predicted_score": f"{round(exp_hg)} - {round(exp_ag)}",
                "expected_goals": f"xG Attesi: {exp_hg:.2f} - {exp_ag:.2f}",
                "probs": {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)},
                "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
                "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
            })
    return results

def get_basketball_predictions(today_str):
    results = []
    if not API_KEY:
        return results

    headers = {"x-apisports-key": API_KEY}

    for league_id, info in BASKETBALL_LEAGUES.items():
        current_season = info["seasons"][0]
        url = f"https://api-sports.io{league_id}&season={current_season}&date={today_str}"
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
            match_time = g["time"]

            # Calcolo medie punti ultimi 3 anni
            h_for, h_ag, a_for, a_ag = [], [], [], []
            weights = [0.50, 0.30, 0.20]
            valid_weights = []

            for idx, season in enumerate(info["seasons"]):
                try:
                    st_h = requests.get(f"https://api-sports.io{league_id}&season={season}&team={home_id}", headers=headers).json().get("response", {})
                    st_a = requests.get(f"https://api-sports.io{league_id}&season={season}&team={away_id}", headers=headers).json().get("response", {})
                    
                    hf = float(st_h["points"]["for"]["average"]["home"])
                    ha = float(st_h["points"]["against"]["average"]["home"])
                    af = float(st_a["points"]["for"]["average"]["away"])
                    aa = float(st_a["points"]["against"]["average"]["away"])

                    h_for.append(hf); h_ag.append(ha)
                    a_for.append(af); a_ag.append(aa)
                    valid_weights.append(weights[idx])
                except:
                    continue

            if not valid_weights:
                continue

            exp_home_pts = (np.average(h_for, weights=valid_weights) + np.average(a_ag, weights=valid_weights)) / 2
            exp_away_pts = (np.average(a_for, weights=valid_weights) + np.average(h_ag, weights=valid_weights)) / 2
            diff = exp_home_pts - exp_away_pts
            
            # Probabilità vittoria stimata tramite curva logistica sullo scarto punti
            prob_1 = round(100 / (1 + np.exp(-0.15 * diff)))
            prob_2 = 100 - prob_1

            results.append({
                "sport": "Basket",
                "league": info["name"],
                "time": match_time,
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
    today_str = datetime.now().strftime("%Y-%m-%d")
    print(f"Elaborazione partite reali per il {today_str}...")

    all_predictions = get_football_predictions(today_str) + get_basketball_predictions(today_str)

    output = {
        "last_update": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "date": today_str,
		"matches": all_predictions
}
os.makedirs("data", exist_ok=True)
with open("data/pronostici.json", "w", encoding="utf-8") as f:
json.dump(output, f, indent=4, ensure_ascii=False)
print(f"Completato! Trovate e analizzate {len(all_predictions)} partite.")
if name == "main":
main()
