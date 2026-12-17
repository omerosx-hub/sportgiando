import json
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

FOOTBALL_LEAGUES = {
    "ita.1": {"name": "Serie A", "code": "I1"},
    "eng.1": {"name": "Premier League", "code": "E0"},
    "ger.1": {"name": "Bundesliga", "code": "D1"}
}

TEAM_MAPPING = {
    "AC Milan": "Milan", "Internazionale": "Inter", "Inter Milan": "Inter",
    "AS Roma": "Roma", "Lazio": "Lazio", "Juventus": "Juventus",
    "Napoli": "Napoli", "Atalanta": "Atalanta", "Fiorentina": "Fiorentina",
    "Bologna": "Bologna", "Torino": "Torino", "Udinese": "Udinese",
    "Genoa": "Genoa", "Cagliari": "Cagliari", "Hellas Verona": "Verona",
    "Empoli": "Empoli", "Lecce": "Lecce", "Parma": "Parma",
    "Como": "Como", "Venezia": "Venezia", "Monza": "Monza",
    "Cremonese": "Cremonese", "Pisa": "Pisa", "Sassuolo": "Sassuolo",
    "Manchester United": "Man United", "Manchester City": "Man City",
    "Newcastle United": "Newcastle", "Tottenham Hotspur": "Tottenham",
    "Arsenal": "Arsenal", "Liverpool": "Liverpool", "Chelsea": "Chelsea",
    "Aston Villa": "Aston Villa", "West Ham United": "West Ham",
    "Brighton & Hove Albion": "Brighton", "Wolverhampton Wanderers": "Wolves",
    "Crystal Palace": "Crystal Palace", "Fulham": "Fulham",
    "Brentford": "Brentford", "Everton": "Everton",
    "Nottingham Forest": "Nott'm Forest", "AFC Bournemouth": "Bournemouth",
    "Leicester City": "Leicester", "Southampton": "Southampton",
    "Ipswich Town": "Ipswich", "Leeds United": "Leeds",
    "Burnley": "Burnley", "Sunderland": "Sunderland",
    "Bayern Munich": "Bayern Munich", "Borussia Dortmund": "Dortmund",
    "RB Leipzig": "RB Leipzig", "Bayer Leverkusen": "Leverkusen",
    "Eintracht Frankfurt": "Ein Frankfurt", "VfB Stuttgart": "Stuttgart",
    "Borussia Mönchengladbach": "M'gladbach", "VfL Wolfsburg": "Wolfsburg",
    "SC Freiburg": "Freiburg", "TSG Hoffenheim": "Hoffenheim",
    "Mainz": "Mainz", "FC Augsburg": "Augsburg",
    "Werder Bremen": "Werder Bremen", "1. FC Union Berlin": "Union Berlin",
    "VfL Bochum": "Bochum", "FC St. Pauli": "St Pauli",
    "Holstein Kiel": "Holstein Kiel", "1. FC Heidenheim": "Heidenheim",
    "1. FC Cologne": "FC Koln", "Hamburg SV": "Hamburg"
}

def normalize_team(name):
    return TEAM_MAPPING.get(name, name)

def load_historical_football(code):
    seasons = ["2627", "2526", "2425"]
    weights = [0.50, 0.30, 0.20]
    dfs = []
    host = ".".join(["www", "football-data", "co", "uk"])
    for idx, s in enumerate(seasons):
        url = f"https://{host}/mmz4281/{s}/{code}.csv"
        try:
            df = pd.read_csv(url, encoding='latin1')
            cols = ['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR']
            df = df[[c for c in cols if c in df.columns]].dropna()
            if not df.empty:
                df['Weight'] = weights[idx]
                dfs.append(df)
        except Exception as e:
            print(f"CSV storico non disponibile {code} {s}: {e}")
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def get_football_predictions(now_dt):
    results = []
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/soccer"
    seen_ids = set()

    for slug, info in FOOTBALL_LEAGUES.items():
        df = load_historical_football(info["code"])
        if df.empty:
            continue

        avg_hg = np.average(df['FTHG'], weights=df['Weight'])
        avg_ag = np.average(df['FTAG'], weights=df['Weight'])
        league_count = 0

        for i in range(8):
            day_str = (now_dt + timedelta(days=i)).strftime("%Y%m%d")
            url = f"{base_url}/{slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(url, headers=HEADERS, timeout=10).json().get("events", [])
            except:
                continue

            for ev in events:
                if ev["id"] in seen_ids:
                    continue
                seen_ids.add(ev["id"])

                comp = ev["competitions"][0]
                competitors = comp["competitors"]
                home_c = next(c for c in competitors if c["homeAway"] == "home")
                away_c = next(c for c in competitors if c["homeAway"] == "away")

                raw_home = home_c["team"]["displayName"]
                raw_away = away_c["team"]["displayName"]
                home = normalize_team(raw_home)
                away = normalize_team(raw_away)
                match_dt = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M")

                if home not in df['HomeTeam'].values or away not in df['AwayTeam'].values:
                    print(f"Squadra da mappare: {raw_home} ({home}) vs {raw_away} ({away})")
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
                for g1 in range(8):
                    for g2 in range(8):
                        p = poisson.pmf(g1, exp_hg) * poisson.pmf(g2, exp_ag)
                        if g1 > g2: p1 += p
                        elif g1 == g2: px += p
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
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": raw_home,
                    "away": raw_away,
                    "predicted_score": f"{round(exp_hg)} - {round(exp_ag)}",
                    "expected_goals": f"xG Attesi: {exp_hg:.2f} - {exp_ag:.2f}",
                    "probs": {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)},
                    "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
                    "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
                })
                league_count += 1
        print(f"Calcio {info['name']}: elaborate {league_count} partite nei prossimi 7 giorni")
    return results
def get_basketball_predictions(now_dt):
    results = []
    leagues = [
        ("NBA", "nba"),
        ("WNBA", "wnba")
    ]
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/basketball"
    seen_ids = set()

    for league_name, slug in leagues:
        team_stats = {}
        try:
            standings_url = f"https://{api_host}/apis/v2/sports/basketball/{slug}/standings"
            st_data = requests.get(standings_url, headers=HEADERS, timeout=10).json()
            for child in st_data.get("children", []):
                for entry in child.get("standings", {}).get("entries", []):
                    t_name = entry["team"]["displayName"]
                    stats_map = {s["name"]: float(s["value"]) for s in entry.get("stats", []) if "value" in s}
                    ppg = stats_map.get("avgPointsFor", 112.0 if slug == "nba" else 82.0)
                    oppg = stats_map.get("avgPointsAgainst", 112.0 if slug == "nba" else 82.0)
                    team_stats[t_name] = {"ppg": ppg, "oppg": oppg}
        except Exception as e:
            print(f"Info standings {league_name}: {e}")

        league_count = 0
        for i in range(8):
            day_str = (now_dt + timedelta(days=i)).strftime("%Y%m%d")
            sb_url = f"{base_url}/{slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(sb_url, headers=HEADERS, timeout=10).json().get("events", [])
            except:
                continue

            for ev in events:
                if ev["id"] in seen_ids:
                    continue
                seen_ids.add(ev["id"])

                comp = ev["competitions"][0]
                competitors = comp["competitors"]
                home_c = next(c for c in competitors if c["homeAway"] == "home")
                away_c = next(c for c in competitors if c["homeAway"] == "away")

                home_name = home_c["team"]["displayName"]
                away_name = away_c["team"]["displayName"]
                match_dt = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M")

                default_pts = 113.0 if slug == "nba" else 82.0
                h_st = team_stats.get(home_name, {"ppg": default_pts, "oppg": default_pts})
                a_st = team_stats.get(away_name, {"ppg": default_pts, "oppg": default_pts})

                exp_home = (h_st["ppg"] + a_st["oppg"]) / 2 + 1.5
                exp_away = (a_st["ppg"] + h_st["oppg"]) / 2 - 1.5
                diff = exp_home - exp_away

                prob_1 = round(100 / (1 + np.exp(-0.15 * diff)))
                prob_2 = 100 - prob_1

                results.append({
                    "sport": "Basket",
                    "league": league_name,
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": home_name,
                    "away": away_name,
                    "predicted_score": f"{round(exp_home)} - {round(exp_away)}",
                    "expected_goals": f"Totale Punti: {exp_home + exp_away:.1f}",
                    "probs": {"1": prob_1, "X": 0, "2": prob_2},
                    "corners": f"Media Offensiva: {h_st['ppg']:.1f}/{a_st['ppg']:.1f}",
                    "cards": f"Handicap: {home_c['team']['abbreviation']} {-diff:+.1f}"
                })
                league_count += 1
        print(f"Basket {league_name}: elaborate {league_count} partite nei prossimi 7 giorni")
    return results

def main():
    now = datetime.now()
    print(f"Avvio calcolo pronostici 7 giorni dal {now.strftime('%d/%m/%Y')}...")

    all_predictions = get_football_predictions(now) + get_basketball_predictions(now)
    all_predictions.sort(key=lambda x: x["sort_key"])

    output = {
        "last_update": now.strftime("%d/%m/%Y %H:%M"),
        "date_range": f"{now.strftime('%d/%m')} - {(now + timedelta(days=7)).strftime('%d/%m')}",
        "matches": all_predictions
    }

    os.makedirs("data", exist_ok=True)
    with open("data/pronostici.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)
    print(f"Completato! Salvate {len(all_predictions)} partite nei prossimi 7 giorni.")

if __name__ == "__main__":
    main()
