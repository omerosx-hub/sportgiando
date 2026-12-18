import json
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

FOOTBALL_LEAGUES = {
    "ita.1": {"name": "Serie A", "code": "I1", "sport": "soccer"},
    "ita.2": {"name": "Serie B", "code": "I2", "sport": "soccer"},
    "eng.1": {"name": "Premier League", "code": "E0", "sport": "soccer"},
    "eng.2": {"name": "Championship", "code": "E1", "sport": "soccer"},
    "ger.1": {"name": "Bundesliga", "code": "D1", "sport": "soccer"},
    "ger.2": {"name": "2. Bundesliga", "code": "D2", "sport": "soccer"}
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
    "Palermo": "Palermo", "Sampdoria": "Sampdoria", "Bari": "Bari",
    "Spezia": "Spezia", "Catanzaro": "Catanzaro", "Modena": "Modena",
    "Reggiana": "Reggiana", "Brescia": "Brescia", "Cosenza": "Cosenza",
    "Sudtirol": "Sudtirol", "FC Südtirol": "Sudtirol", "Salernitana": "Salernitana",
    "Frosinone": "Frosinone", "Cesena": "Cesena", "Mantova": "Mantova",
    "Juve Stabia": "Juve Stabia", "Carrarese": "Carrarese", "Cittadella": "Cittadella",
    "US Avellino": "Avellino",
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
    "Sheffield United": "Sheffield United", "Sheffield Wednesday": "Sheffield Weds",
    "West Bromwich Albion": "West Brom", "Middlesbrough": "Middlesbrough",
    "Norwich City": "Norwich", "Coventry City": "Coventry",
    "Hull City": "Hull", "Stoke City": "Stoke", "Watford": "Watford",
    "Bristol City": "Bristol City", "Preston North End": "Preston",
    "Cardiff City": "Cardiff", "Swansea City": "Swansea",
    "Blackburn Rovers": "Blackburn", "Millwall": "Millwall",
    "Queens Park Rangers": "QPR", "Plymouth Argyle": "Plymouth",
    "Luton Town": "Luton", "Derby County": "Derby",
    "Portsmouth": "Portsmouth", "Oxford United": "Oxford",
    "Birmingham City": "Birmingham", "Charlton Athletic": "Charlton",
    "Bayern Munich": "Bayern Munich", "Borussia Dortmund": "Dortmund",
    "RB Leipzig": "RB Leipzig", "Bayer Leverkusen": "Leverkusen",
    "Eintracht Frankfurt": "Ein Frankfurt", "VfB Stuttgart": "Stuttgart",
    "Borussia Mönchengladbach": "M'gladbach", "VfL Wolfsburg": "Wolfsburg",
    "SC Freiburg": "Freiburg", "TSG Hoffenheim": "Hoffenheim",
    "Mainz": "Mainz", "FC Augsburg": "Augsburg",
    "Werder Bremen": "Werder Bremen", "1. FC Union Berlin": "Union Berlin",
    "VfL Bochum": "Bochum", "FC St. Pauli": "St Pauli", "St. Pauli": "St Pauli",
    "Holstein Kiel": "Holstein Kiel", "1. FC Heidenheim": "Heidenheim",
    "1. FC Heidenheim 1846": "Heidenheim", "1. FC Cologne": "FC Koln",
    "FC Cologne": "FC Koln", "Hamburg SV": "Hamburg", "Hamburger SV": "Hamburg",
    "Hertha Berlin": "Hertha", "FC Schalke 04": "Schalke 04",
    "Fortuna Düsseldorf": "Fortuna Dusseldorf", "Hannover 96": "Hannover",
    "Karlsruher SC": "Karlsruhe", "SC Paderborn 07": "Paderborn",
    "1. FC Nürnberg": "Nurnberg", "1. FC Kaiserslautern": "Kaiserslautern",
    "1. FC Magdeburg": "Magdeburg", "SpVgg Greuther Fürth": "Greuther Furth",
    "SV Elversberg": "Elversberg", "SV Darmstadt 98": "Darmstadt",
    "Eintracht Braunschweig": "Braunschweig", "TSV Eintracht Braunschweig": "Braunschweig",
    "SSV Ulm 1846": "Ulm", "Preussen Münster": "Preussen Munster",
    "Jahn Regensburg": "Regensburg", "Dynamo Dresden": "Dresden",
    "Arminia Bielefeld": "Bielefeld"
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
                df['SeasonIdx'] = idx
                dfs.append(df)
        except:
            continue
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def apply_recent_form_boost(games_df):
    w = np.array(games_df['Weight'], dtype=float, copy=True)
    current_mask = np.array(games_df['SeasonIdx'] == 0, dtype=bool)
    current_indices = np.where(current_mask)[0]
    if len(current_indices) > 0:
        last_5 = current_indices[-5:]
        w[last_5] = 0.75
    return w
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

                status_state = ev.get("status", {}).get("type", {}).get("state", "pre")
                if status_state != "pre":
                    continue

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
                    continue

                h_games = df[df['HomeTeam'] == home]
                a_games = df[df['AwayTeam'] == away]
                h_w = apply_recent_form_boost(h_games)
                a_w = apply_recent_form_boost(a_games)

                h_att = np.average(h_games['FTHG'], weights=h_w) / avg_hg
                h_def = np.average(h_games['FTAG'], weights=h_w) / avg_ag
                a_att = np.average(a_games['FTAG'], weights=a_w) / avg_ag
                a_def = np.average(a_games['FTHG'], weights=a_w) / avg_hg

                exp_hg = h_att * a_def * avg_hg
                exp_ag = a_att * h_def * avg_ag

                p1, px, p2, p_over25, p_btts = 0, 0, 0, 0, 0
                for g1 in range(8):
                    for g2 in range(8):
                        p = poisson.pmf(g1, exp_hg) * poisson.pmf(g2, exp_ag)
                        if g1 > g2: p1 += p
                        elif g1 == g2: px += p
                        else: p2 += p
                        if (g1 + g2) > 2.5: p_over25 += p
                        if g1 > 0 and g2 > 0: p_btts += p

                exp_corners = (np.average(h_games['HC'] + h_games['AC'], weights=h_w) +
                               np.average(a_games['HC'] + a_games['AC'], weights=a_w)) / 2

                h_cards = h_games['HY'] + h_games['AY'] + (h_games['HR'] + h_games['AR']) * 2
                a_cards = a_games['HY'] + a_games['AY'] + (a_games['HR'] + a_games['AR']) * 2
                exp_cards = (np.average(h_cards, weights=h_w) +
                             np.average(a_cards, weights=a_w)) / 2

                results.append({
                    "event_id": str(ev["id"]),
                    "sport_slug": "soccer",
                    "league_slug": slug,
                    "sport": "Calcio",
                    "league": info["name"],
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": raw_home,
                    "away": raw_away,
                    "predicted_score": f"{round(exp_hg)} - {round(exp_ag)}",
                    "expected_goals": f"xG Attesi: {exp_hg:.2f} - {exp_ag:.2f}",
                    "probs": {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)},
                    "over25": f"{round(p_over25 * 100)}% ({'Over 2.5' if p_over25 >= 0.5 else 'Under 2.5'})",
                    "btts": f"{round(p_btts * 100)}% ({'Gol' if p_btts >= 0.5 else 'NoGol'})",
                    "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
                    "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
                })
    return results

def load_3yr_basketball_stats(api_host, slug):
    seasons = [2027, 2026, 2025] if slug == "nba" else [2026, 2025, 2024]
    weights = [0.50, 0.30, 0.20]
    raw_stats = {}

    for idx, yr in enumerate(seasons):
        url = f"https://{api_host}/apis/v2/sports/basketball/{slug}/standings?season={yr}"
        try:
            st_data = requests.get(url, headers=HEADERS, timeout=10).json()
            for child in st_data.get("children", []):
                for entry in child.get("standings", {}).get("entries", []):
                    t_name = entry["team"]["displayName"]
                    s_map = {s["name"]: float(s["value"]) for s in entry.get("stats", []) if "value" in s}
                    if "avgPointsFor" in s_map and "avgPointsAgainst" in s_map:
                        raw_stats.setdefault(t_name, []).append((s_map["avgPointsFor"], s_map["avgPointsAgainst"], weights[idx]))
        except:
            continue

    weighted_stats = {}
    for t_name, records in raw_stats.items():
        weighted_stats[t_name] = {
            "ppg": np.average([r[0] for r in records], weights=[r[2] for r in records]),
            "oppg": np.average([r[1] for r in records], weights=[r[2] for r in records])
        }
    return weighted_stats

def get_basketball_predictions(now_dt):
    results = []
    leagues = [("NBA", "nba"), ("WNBA", "wnba")]
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/basketball"
    seen_ids = set()

    for league_name, slug in leagues:
        default_pts = 113.0 if slug == "nba" else 82.0
        team_stats = load_3yr_basketball_stats(api_host, slug)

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

                status_state = ev.get("status", {}).get("type", {}).get("state", "pre")
                if status_state != "pre":
                    continue

                comp = ev["competitions"][0]
                competitors = comp["competitors"]
                home_c = next(c for c in competitors if c["homeAway"] == "home")
                away_c = next(c for c in competitors if c["homeAway"] == "away")

                home_name = home_c["team"]["displayName"]
                away_name = away_c["team"]["displayName"]
                match_dt = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M")

                h_st = team_stats.get(home_name, {"ppg": default_pts, "oppg": default_pts})
                a_st = team_stats.get(away_name, {"ppg": default_pts, "oppg": default_pts})

                exp_home = (h_st["ppg"] + a_st["oppg"]) / 2 + 1.5
                exp_away = (a_st["ppg"] + h_st["oppg"]) / 2 - 1.5
                diff = exp_home - exp_away
                tot_pts = exp_home + exp_away

                prob_1 = round(100 / (1 + np.exp(-0.15 * diff)))
                prob_2 = 100 - prob_1

                results.append({
                    "event_id": str(ev["id"]),
                    "sport_slug": "basketball",
                    "league_slug": slug,
                    "sport": "Basket",
                    "league": league_name,
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": home_name,
                    "away": away_name,
                    "predicted_score": f"{round(exp_home)} - {round(exp_away)}",
                    "expected_goals": f"Totale Punti: {tot_pts:.1f}",
                    "probs": {"1": prob_1, "X": 0, "2": prob_2},
                    "over25": f"Linea O/U: {tot_pts:.1f}",
                    "btts": f"Scarto: {abs(diff):.1f} pt",
                    "corners": f"Offesa: {h_st['ppg']:.1f} / {a_st['ppg']:.1f}",
                    "cards": f"Handicap: {home_c['team']['abbreviation']} {-diff:+.1f}"
                })
    return results
def update_and_verify_history(now_dt, new_predictions):
    history_file = "data/storico_verifiche.json"
    archive = {}

    # 1. Carica l'archivio esistente e i pronostici del giro precedente
    for path in [history_file, "data/pronostici.json"]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    items = data.get("records", []) if path == history_file else data.get("matches", [])
                    for item in items:
                        eid = item.get("event_id")
                        if eid and eid not in archive:
                            archive[eid] = item
            except:
                pass

    # Aggiunge/aggiorna i pronostici delle partite non ancora iniziate
    for pred in new_predictions:
        eid = pred.get("event_id")
        if eid and archive.get(eid, {}).get("status") != "finished":
            archive[eid] = pred

    # 2. Scarica i risultati reali degli ultimi 4 giorni per verificare le gare concluse
    api_host = ".".join(["site", "api", "espn", "com"])
    leagues_to_check = [
        ("soccer", "ita.1"), ("soccer", "ita.2"),
        ("soccer", "eng.1"), ("soccer", "eng.2"),
        ("soccer", "ger.1"), ("soccer", "ger.2"),
        ("basketball", "nba"), ("basketball", "wnba")
    ]
    completed_scores = {}

    for sport_slug, league_slug in leagues_to_check:
        for d in range(5):
            day_str = (now_dt - timedelta(days=d)).strftime("%Y%m%d")
            url = f"https://{api_host}/apis/site/v2/sports/{sport_slug}/{league_slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(url, headers=HEADERS, timeout=8).json().get("events", [])
                for ev in events:
                    st = ev.get("status", {}).get("type", {})
                    if st.get("completed") or st.get("state") == "post":
                        comp = ev["competitions"][0]["competitors"]
                        h_c = next(c for c in comp if c["homeAway"] == "home")
                        a_c = next(c for c in comp if c["homeAway"] == "away")
                        completed_scores[str(ev["id"])] = (int(h_c["score"]), int(a_c["score"]))
            except:
                continue

    # 3. Confronta Pronostico vs Risultato Reale
    verified_list = []
    for eid, rec in archive.items():
        if eid in completed_scores and rec.get("status") != "finished":
            hg, ag = completed_scores[eid]
            rec["status"] = "finished"
            rec["actual_score"] = f"{hg} - {ag}"

            # Esito reale
            actual_sign = "1" if hg > ag else ("2" if ag > hg else "X")
            p = rec["probs"]
            pred_sign = max(p, key=p.get)
            rec["hit_1x2"] = (actual_sign == pred_sign)
            rec["pred_sign"] = pred_sign

            if rec["sport"] == "Calcio":
                pred_over = "Over 2.5" in rec.get("over25", "")
                actual_over = (hg + ag) > 2.5
                rec["hit_over"] = (pred_over == actual_over)

                pred_btts = "(Gol)" in rec.get("btts", "")
                actual_btts = (hg > 0 and ag > 0)
                rec["hit_btts"] = (pred_btts == actual_btts)
            else:
                rec["hit_over"] = None
                rec["hit_btts"] = None

        if rec.get("status") == "finished":
            verified_list.append(rec)

    verified_list.sort(key=lambda x: x.get("sort_key", ""), reverse=True)
    verified_list = verified_list[:150]  # Mantiene le ultime 150 partite verificate

    # Calcolo statistiche di precisione
    tot_1x2 = len(verified_list)
    win_1x2 = sum(1 for r in verified_list if r.get("hit_1x2"))
    soccer_list = [r for r in verified_list if r.get("sport") == "Calcio"]
    win_over = sum(1 for r in soccer_list if r.get("hit_over"))
    win_btts = sum(1 for r in soccer_list if r.get("hit_btts"))

    stats = {
        "total": tot_1x2,
        "acc_1x2": round((win_1x2 / tot_1x2) * 100) if tot_1x2 > 0 else 0,
        "acc_over": round((win_over / len(soccer_list)) * 100) if len(soccer_list) > 0 else 0,
        "acc_btts": round((win_btts / len(soccer_list)) * 100) if len(soccer_list) > 0 else 0
    }

    # Salva tutto (anche le gare in attesa di verifica)
    all_records = verified_list + [r for r in archive.values() if r.get("status") != "finished"]
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump({"stats": stats, "records": all_records}, f, indent=4, ensure_ascii=False)
    print(f"Verifica completata: {tot_1x2} gare archiviate (Precisione 1X2: {stats['acc_1x2']}%)")

def main():
    now = datetime.now()
    print(f"Avvio calcolo e verifica dal {now.strftime('%d/%m/%Y')}...")

    all_predictions = get_football_predictions(now) + get_basketball_predictions(now)
    all_predictions.sort(key=lambda x: x["sort_key"])

    os.makedirs("data", exist_ok=True)
    update_and_verify_history(now, all_predictions)

    output = {
        "last_update": now.strftime("%d/%m/%Y %H:%M"),
        "date_range": f"{now.strftime('%d/%m')} - {(now + timedelta(days=7)).strftime('%d/%m')}",
        "matches": all_predictions
    }

    with open("data/pronostici.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)
    print(f"Completato! Salvate {len(all_predictions)} partite future.")

if __name__ == "__main__":
    main()
