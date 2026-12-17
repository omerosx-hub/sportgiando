import json
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

FOOTBALL_LEAGUES = {
    "I1": "Serie A",
    "E0": "Premier League",
    "D1": "Bundesliga"
}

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
            print(f"CSV storico non disponibile {code} {s}: {e}")
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def get_football_predictions(now_dt):
    results = []
    fixtures_url = "https://" + "www.football-data.co.uk" + "/fixtures.csv"
    try:
        fix_df = pd.read_csv(fixtures_url, encoding='latin1')
    except Exception as e:
        print(f"Errore lettura fixtures.csv: {e}")
        return results

    limit_dt = now_dt + timedelta(days=7)

    for code, league_name in FOOTBALL_LEAGUES.items():
        df = load_historical_football(code)
        if df.empty:
            continue

        avg_hg = np.average(df['FTHG'], weights=df['Weight'])
        avg_ag = np.average(df['FTAG'], weights=df['Weight'])

        league_fix = fix_df[fix_df['Div'] == code]
        print(f"Calcio {league_name}: trovate {len(league_fix)} partite in calendario")

        for _, row in league_fix.iterrows():
            try:
                date_str = str(row['Date']).strip()
                time_str = str(row.get('Time', '15:00')).strip()
                if len(date_str) == 8:
                    match_dt = datetime.strptime(f"{date_str} {time_str}", "%d/%m/%y %H:%M")
                else:
                    match_dt = datetime.strptime(f"{date_str} {time_str}", "%d/%m/%Y %H:%M")
            except:
                continue

            if not (now_dt - timedelta(hours=3) <= match_dt <= limit_dt):
                continue

            home = str(row['HomeTeam']).strip()
            away = str(row['AwayTeam']).strip()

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
                "league": league_name,
                "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                "time": match_dt.strftime("%d/%m %H:%M"),
                "home": home,
                "away": away,
                "predicted_score": f"{round(exp_hg)} - {round(exp_ag)}",
                "expected_goals": f"xG Attesi: {exp_hg:.2f} - {exp_ag:.2f}",
                "probs": {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)},
                "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
                "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
            })
    return results
def get_basketball_predictions(now_dt):
    results = []
    leagues = [
        ("NBA", "nba"),
        ("WNBA", "wnba")
    ]
    base_url = "https://" + "https://espn.com"

    for league_name, slug in leagues:
        # 1. Scarica le medie punti reali delle squadre
        team_stats = {}
        try:
            standings_url = f"{base_url}/{slug}/standings"
            st_data = requests.get(standings_url, timeout=10).json()
            for child in st_data.get("children", []):
                for entry in child.get("standings", {}).get("entries", []):
                    t_name = entry["team"]["displayName"]
                    stats_map = {s["name"]: float(s["value"]) for s in entry.get("stats", []) if "value" in s}
                    ppg = stats_map.get("avgPointsFor", 112.0 if slug == "nba" else 82.0)
                    oppg = stats_map.get("avgPointsAgainst", 112.0 if slug == "nba" else 82.0)
                    team_stats[t_name] = {"ppg": ppg, "oppg": oppg}
        except Exception as e:
            print(f"Info standings {league_name}: {e}")

        # 2. Scarica le partite dei prossimi 7 giorni
        for i in range(8):
            day_dt = now_dt + timedelta(days=i)
            date_param = day_dt.strftime("%Y%m%d")
            sb_url = f"{base_url}/{slug}/scoreboard?dates={date_param}"
            try:
                sb_data = requests.get(sb_url, timeout=10).json()
                events = sb_data.get("events", [])
            except:
                continue

            for ev in events:
                comp = ev["competitions"][0]
                competitors = comp["competitors"]
                home_c = next(c for c in competitors if c["homeAway"] == "home")
                away_c = next(c for c in competitors if c["homeAway"] == "away")

                home_name = home_c["team"]["displayName"]
                away_name = away_c["team"]["displayName"]
                raw_date = ev["date"]
                match_dt = datetime.strptime(raw_date[:16], "%Y-%m-%dT%H:%M")

                default_pts = 113.0 if slug == "nba" else 82.0
                h_st = team_stats.get(home_name, {"ppg": default_pts, "oppg": default_pts})
                a_st = team_stats.get(away_name, {"ppg": default_pts, "oppg": default_pts})

                # Fattore campo +2.5 punti in casa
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


