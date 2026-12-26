import json
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")

FOOTBALL_LEAGUES = {
    "ita.1": {"name": "Serie A", "code": "I1", "odds_key": "soccer_italy_serie_a"},
    "ita.2": {"name": "Serie B", "code": "I2", "odds_key": ""},
    "eng.1": {"name": "Premier League", "code": "E0", "odds_key": "soccer_epl"},
    "eng.2": {"name": "Championship", "code": "E1", "odds_key": ""},
    "ger.1": {"name": "Bundesliga", "code": "D1", "odds_key": "soccer_germany_bundesliga"},
    "ger.2": {"name": "2. Bundesliga", "code": "D2", "odds_key": ""},
    "esp.1": {"name": "La Liga", "code": "SP1", "odds_key": "soccer_spain_la_liga"},
    "esp.2": {"name": "La Liga 2", "code": "SP2", "odds_key": ""},
    "fra.1": {"name": "Ligue 1", "code": "F1", "odds_key": "soccer_france_ligue_one"},
    "fra.2": {"name": "Ligue 2", "code": "F2", "odds_key": ""},
    "ned.1": {"name": "Eredivisie", "code": "N1", "odds_key": "soccer_netherlands_eredivisie"},
    "uefa.champions": {"name": "Champions League", "code": "", "odds_key": "soccer_uefa_champs_league"},
    "uefa.europa": {"name": "Europa League", "code": "", "odds_key": "soccer_uefa_europa_league"},
    "uefa.europa.conf": {"name": "Conference League", "code": "", "odds_key": "soccer_uefa_europa_conference_league"},
    "ita.coppa_italia": {"name": "Coppa Italia", "code": "", "odds_key": "soccer_italy_coppa_italia"},
    "eng.fa": {"name": "FA Cup", "code": "", "odds_key": "soccer_fa_cup"},
    "eng.league_cup": {"name": "EFL Cup", "code": "", "odds_key": "soccer_england_efl_cup"},
    "esp.copa_del_rey": {"name": "Copa del Rey", "code": "", "odds_key": "soccer_spain_copa_del_rey"},
    "ger.dfb_pokal": {"name": "DFB-Pokal", "code": "", "odds_key": "soccer_germany_dfb_pokal"},
    "fra.coupe_de_france": {"name": "Coupe de France", "code": "", "odds_key": "soccer_france_coupe_de_france"}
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
    "US Avellino": "Avellino", "Manchester United": "Man United",
    "Manchester City": "Man City", "Newcastle United": "Newcastle",
    "Tottenham Hotspur": "Tottenham", "Arsenal": "Arsenal",
    "Liverpool": "Liverpool", "Chelsea": "Chelsea", "Aston Villa": "Aston Villa",
    "West Ham United": "West Ham", "Brighton & Hove Albion": "Brighton",
    "Wolverhampton Wanderers": "Wolves", "Crystal Palace": "Crystal Palace",
    "Fulham": "Fulham", "Brentford": "Brentford", "Everton": "Everton",
    "Nottingham Forest": "Nott'm Forest", "AFC Bournemouth": "Bournemouth",
    "Leicester City": "Leicester", "Southampton": "Southampton",
    "Ipswich Town": "Ipswich", "Leeds United": "Leeds", "Burnley": "Burnley",
    "Sunderland": "Sunderland", "Sheffield United": "Sheffield United",
    "Sheffield Wednesday": "Sheffield Weds", "West Bromwich Albion": "West Brom",
    "Middlesbrough": "Middlesbrough", "Norwich City": "Norwich",
    "Coventry City": "Coventry", "Hull City": "Hull", "Stoke City": "Stoke",
    "Watford": "Watford", "Bristol City": "Bristol City",
    "Preston North End": "Preston", "Cardiff City": "Cardiff",
    "Swansea City": "Swansea", "Blackburn Rovers": "Blackburn",
    "Millwall": "Millwall", "Queens Park Rangers": "QPR",
    "Plymouth Argyle": "Plymouth", "Luton Town": "Luton",
    "Derby County": "Derby", "Portsmouth": "Portsmouth",
    "Oxford United": "Oxford", "Birmingham City": "Birmingham",
    "Charlton Athletic": "Charlton", "Bayern Munich": "Bayern Munich",
    "Bolton Wanderers": "Bolton", "Bolton": "Bolton",
    "Borussia Dortmund": "Dortmund", "RB Leipzig": "RB Leipzig",
    "Bayer Leverkusen": "Leverkusen", "Eintracht Frankfurt": "Ein Frankfurt",
    "VfB Stuttgart": "Stuttgart", "Borussia Mönchengladbach": "M'gladbach",
    "VfL Wolfsburg": "Wolfsburg", "SC Freiburg": "Freiburg",
    "TSG Hoffenheim": "Hoffenheim", "Mainz": "Mainz", "FC Augsburg": "Augsburg",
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
    "Eintracht Braunschweig": "Braunschweig",
    "TSV Eintracht Braunschweig": "Braunschweig", "SSV Ulm 1846": "Ulm",
    "Preussen Münster": "Preussen Munster", "Jahn Regensburg": "Regensburg",
    "Dynamo Dresden": "Dresden", "Arminia Bielefeld": "Bielefeld",
    "Real Madrid": "Real Madrid", "FC Barcelona": "Barcelona", "Barcelona": "Barcelona",
    "Atletico Madrid": "Ath Madrid", "Atlético Madrid": "Ath Madrid",
    "Athletic Club": "Ath Bilbao", "Athletic Bilbao": "Ath Bilbao",
    "Real Sociedad": "Sociedad", "Real Betis": "Betis", "Villarreal": "Villarreal",
    "Valencia": "Valencia", "Sevilla": "Sevilla", "Girona": "Girona",
    "Celta Vigo": "Celta", "RC Celta": "Celta", "Osasuna": "Osasuna",
    "Getafe": "Getafe", "Rayo Vallecano": "Vallecano", "RCD Mallorca": "Mallorca",
    "Mallorca": "Mallorca", "Deportivo Alaves": "Alaves", "Alavés": "Alaves",
    "UD Las Palmas": "Las Palmas", "Las Palmas": "Las Palmas",
    "Espanyol": "Espanol", "RCD Espanyol": "Espanol",
    "Real Valladolid": "Valladolid", "Leganes": "Leganes", "CD Leganés": "Leganes",
    "Levante": "Levante", "Elche": "Elche", "Real Oviedo": "Oviedo",
    "Sporting Gijon": "Sp Gijon", "Real Zaragoza": "Zaragoza",
    "Racing Santander": "Santander", "Eibar": "Eibar", "Granada": "Granada",
    "Almeria": "Almeria", "Cadiz": "Cadiz", "Tenerife": "Tenerife",
    "Paris Saint-Germain": "Paris SG", "PSG": "Paris SG",
    "Olympique Marseille": "Marseille", "Marseille": "Marseille",
    "AS Monaco": "Monaco", "Monaco": "Monaco", "Lyon": "Lyon",
    "Olympique Lyonnais": "Lyon", "Lille": "Lille", "LOSC Lille": "Lille",
    "OGC Nice": "Nice", "Nice": "Nice", "RC Lens": "Lens", "Lens": "Lens",
    "Stade Rennais": "Rennes", "Rennes": "Rennes", "Strasbourg": "Strasbourg",
    "RC Strasbourg": "Strasbourg", "Nantes": "Nantes", "FC Nantes": "Nantes",
    "Toulouse": "Toulouse", "Montpellier": "Montpellier",
    "Stade Brestois 29": "Brest", "Brest": "Brest",
    "Stade de Reims": "Reims", "Reims": "Reims",
    "AJ Auxerre": "Auxerre", "Auxerre": "Auxerre",
    "Angers": "Angers", "Saint-Etienne": "St Etienne", "AS Saint-Étienne": "St Etienne",
    "Le Havre": "Le Havre", "FC Lorient": "Lorient", "FC Metz": "Metz",
    "Paris FC": "Paris FC", "Ajax": "Ajax", "AFC Ajax": "Ajax",
    "PSV Eindhoven": "PSV Eindhoven", "PSV": "PSV Eindhoven",
    "Feyenoord": "Feyenoord", "AZ Alkmaar": "AZ Alkmaar", "FC Twente": "Twente",
    "FC Utrecht": "Utrecht", "SC Heerenveen": "Heerenveen",
    "FC Groningen": "Groningen", "NEC Nijmegen": "Nijmegen",
    "Sparta Rotterdam": "Sparta Rotterdam", "Go Ahead Eagles": "Go Ahead Eagles",
    "Fortuna Sittard": "For Sittard", "PEC Zwolle": "Zwolle",
    "Heracles Almelo": "Heracles", "Willem II": "Willem II",
    "RKC Waalwijk": "Waalwijk", "Almere City": "Almere City", "NAC Breda": "NAC Breda"
}

def normalize_team(name):
    return TEAM_MAPPING.get(name, name)

def clean_key(name):
    n = normalize_team(name).lower()
    for word in ["fc ", " fc", "cf ", " cf", "ac ", " as ", "us ", "ssc ", "calcio", "united", "city"]:
        n = n.replace(word, " ")
    return " ".join(n.split())
def fetch_market_odds(sport_key):
    odds_list = []
    if not sport_key or not ODDS_API_KEY:
        return odds_list
    host = ".".join(["api", "the-odds-api", "com"])
    url = f"https://{host}/v4/sports/{sport_key}/odds/?apiKey={ODDS_API_KEY}&regions=eu&markets=h2h&oddsFormat=decimal"
    try:
        res = requests.get(url, timeout=10)
        data = res.json()
        if not isinstance(data, list):
            return odds_list
        for ev in data:
            h_team = ev.get("home_team", "")
            a_team = ev.get("away_team", "")
            bms = ev.get("bookmakers", [])
            if not bms:
                continue
            mkts = bms[0].get("markets", [])
            if not mkts:
                continue
            outcomes = mkts[0].get("outcomes", [])
            o1, ox, o2 = 0.0, 0.0, 0.0
            for out in outcomes:
                if out["name"] == h_team:
                    o1 = float(out["price"])
                elif out["name"] == a_team:
                    o2 = float(out["price"])
                elif out["name"].lower() == "draw":
                    ox = float(out["price"])
            odds_list.append({
                "h": clean_key(h_team),
                "a": clean_key(a_team),
                "odds": {"1": o1, "X": ox, "2": o2}
            })
        print(f"Quote scaricate per {sport_key}: {len(odds_list)} gare")
    except Exception as e:
        print(f"Errore quote {sport_key}: {e}")
    return odds_list

def match_bookie_odds(home_name, away_name, odds_list):
    h_clean = clean_key(home_name)
    a_clean = clean_key(away_name)
    for item in odds_list:
        if (h_clean in item["h"] or item["h"] in h_clean) and (a_clean in item["a"] or item["a"] in a_clean):
            return item["odds"]
    return {"1": 0, "X": 0, "2": 0}

def load_ai_weights():
    default_w = {
        "active": False,
        "samples": 0,
        "over25_thresh": 0.50,
        "leagues": {},
        "market_bonus": {},
        "teams": {}
    }
    for path in ["data/ai_weights.json", "data/storico_verifiche.json"]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                saved = raw.get("stats", {}).get("ai_weights", {}) if path == "data/storico_verifiche.json" else raw
                if isinstance(saved, dict) and saved.get("leagues"):
                    default_w.update(saved)
                    break
            except Exception:
                pass
    if not isinstance(default_w.get("leagues"), dict):
        default_w["leagues"] = {}
    if not isinstance(default_w.get("market_bonus"), dict):
        default_w["market_bonus"] = {}
    if not isinstance(default_w.get("teams"), dict):
        default_w["teams"] = {}
    return default_w

def get_league_params(ai_w, league_name):
    lg = ai_w.get("leagues", {}).get(league_name, {})
    return {
        "home_mult": lg.get("home_mult", 1.0),
        "away_mult": lg.get("away_mult", 1.0),
        "samples": lg.get("samples", 0)
    }

def load_historical_football(code, now_dt):
    if not code:
        return pd.DataFrame()
    seasons = ["2627", "2526", "2425"]
    base_weights = [0.55, 0.30, 0.15]
    dfs = []
    host = ".".join(["www", "football-data", "co", "uk"])
    for idx, s in enumerate(seasons):
        url = f"https://{host}/mmz4281/{s}/{code}.csv"
        try:
            df = pd.read_csv(url, encoding="latin1")
            base_cols = ["HomeTeam", "AwayTeam", "FTHG", "FTAG"]
            opt_cols = ["Date", "HST", "AST", "HC", "AC", "HY", "AY", "HR", "AR"]
            keep = [c for c in base_cols + opt_cols if c in df.columns]
            df = df[keep].dropna(subset=base_cols)
            if df.empty:
                continue
            for c in ["HC", "AC", "HY", "AY", "HR", "AR"]:
                if c not in df.columns:
                    df[c] = 4.5 if c in ["HC", "AC"] else (2.0 if c in ["HY", "AY"] else 0.1)
                else:
                    df[c] = df[c].fillna(df[c].median() if not df[c].dropna().empty else 0)

            if "Date" in df.columns:
                parsed_dates = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
                days_ago = (now_dt - parsed_dates).dt.days.fillna(120 + idx * 365).clip(lower=0)
                decay_w = np.exp(-0.0032 * days_ago) * (1.0 if idx == 0 else (0.65 if idx == 1 else 0.40))
                df["Weight"] = np.clip(decay_w, 0.08, 1.0)
            else:
                df["Weight"] = base_weights[idx]

            df["SeasonIdx"] = idx
            dfs.append(df)
        except Exception:
            continue
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def load_all_european_df(now_dt):
    dfs = []
    for info in FOOTBALL_LEAGUES.values():
        if info.get("code"):
            d = load_historical_football(info["code"], now_dt)
            if not d.empty:
                dfs.append(d)
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def apply_recent_form_boost(games_df):
    w = np.array(games_df["Weight"], dtype=float, copy=True)
    current_mask = np.array(games_df["SeasonIdx"] == 0, dtype=bool)
    current_indices = np.where(current_mask)[0]
    if len(current_indices) > 0:
        w[current_indices[-6:]] *= 1.40
    return w

def get_h2h_factor(df, home, away):
    h2h = df[((df["HomeTeam"] == home) & (df["AwayTeam"] == away)) |
             ((df["HomeTeam"] == away) & (df["AwayTeam"] == home))]
    if len(h2h) < 2:
        return 1.0, 1.0
    last_h2h = h2h.tail(5)
    h_goals, a_goals = [], []
    for _, r in last_h2h.iterrows():
        if r["HomeTeam"] == home:
            h_goals.append(r["FTHG"])
            a_goals.append(r["FTAG"])
        else:
            h_goals.append(r["FTAG"])
            a_goals.append(r["FTHG"])
    avg_h_all = max(df["FTHG"].mean(), 0.5)
    avg_a_all = max(df["FTAG"].mean(), 0.5)
    f_h = np.clip(0.85 + 0.15 * (np.mean(h_goals) / avg_h_all), 0.88, 1.15)
    f_a = np.clip(0.85 + 0.15 * (np.mean(a_goals) / avg_a_all), 0.88, 1.15)
    return float(f_h), float(f_a)

def get_fatigue_multiplier(df, team, match_dt):
    if "Date" not in df.columns:
        return 1.0
    t_games = df[(df["HomeTeam"] == team) | (df["AwayTeam"] == team)].copy()
    if t_games.empty:
        return 1.0
    dates = pd.to_datetime(t_games["Date"], dayfirst=True, errors="coerce").dropna()
    past_dates = dates[dates < match_dt]
    if past_dates.empty:
        return 1.0
    rest_days = (match_dt - past_dates.max()).days
    if rest_days <= 2:
        return 0.92
    elif rest_days == 3:
        return 0.96
    return 1.0

def dixon_coles_tau(g1, g2, lam, mu, rho=-0.12):
    if g1 == 0 and g2 == 0:
        return max(0.0, 1.0 - lam * mu * rho)
    elif g1 == 0 and g2 == 1:
        return max(0.0, 1.0 + lam * rho)
    elif g1 == 1 and g2 == 0:
        return max(0.0, 1.0 + mu * rho)
    elif g1 == 1 and g2 == 1:
        return max(0.0, 1.0 - rho)
    return 1.0

def get_table_form_multiplier(standings_data, league_name, home, away):
    table = standings_data.get(league_name, [])
    if not table:
        return 1.0, 1.0, "", ""

    by_team = {row["team"]: row for row in table}
    h_row = by_team.get(home)
    a_row = by_team.get(away)
    if not h_row or not a_row:
        return 1.0, 1.0, "", ""

    h_ppg = h_row["pts"] / max(h_row["played"], 1)
    a_ppg = a_row["pts"] / max(a_row["played"], 1)

    pts_map = {"V": 3, "N": 1, "P": 0}
    h_form_list = h_row.get("form", [])
    a_form_list = a_row.get("form", [])
    h_form_ppg = sum(pts_map.get(x, 0) for x in h_form_list) / max(len(h_form_list), 1)
    a_form_ppg = sum(pts_map.get(x, 0) for x in a_form_list) / max(len(a_form_list), 1)

    h_strength = 0.60 * h_ppg + 0.40 * h_form_ppg
    a_strength = 0.60 * a_ppg + 0.40 * a_form_ppg
    diff = h_strength - a_strength

    mult_h = float(np.clip(1.0 + diff * 0.036, 0.92, 1.08))
    mult_a = float(np.clip(1.0 - diff * 0.036, 0.92, 1.08))
    return mult_h, mult_a, "".join(h_form_list), "".join(a_form_list)
def get_football_predictions(now_dt, ai_w, standings_data=None):
    standings_data = standings_data or {}
    results = []
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/soccer"
    seen_ids = set()
    market_bonus = ai_w.get("market_bonus", {})
    euro_df_cache = None

    for slug, info in FOOTBALL_LEAGUES.items():
        if info["code"]:
            df = load_historical_football(info["code"], now_dt)
        else:
            if euro_df_cache is None:
                euro_df_cache = load_all_european_df(now_dt)
            df = euro_df_cache

        if df is None or df.empty:
            continue

        lg_p = get_league_params(ai_w, info["name"])
        market_odds = fetch_market_odds(info["odds_key"])
        avg_hg = np.average(df["FTHG"], weights=df["Weight"])
        avg_ag = np.average(df["FTAG"], weights=df["Weight"])

        has_shots = ("HST" in df.columns and "AST" in df.columns and
                     df["HST"].notna().sum() > 20 and df["AST"].notna().sum() > 20)
        if has_shots:
            df_shots = df.dropna(subset=["HST", "AST"])
            avg_hst = max(np.average(df_shots["HST"], weights=df_shots["Weight"]), 1.0)
            avg_ast = max(np.average(df_shots["AST"], weights=df_shots["Weight"]), 1.0)

        for i in range(8):
            day_str = (now_dt + timedelta(days=i)).strftime("%Y%m%d")
            url = f"{base_url}/{slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(url, headers=HEADERS, timeout=10).json().get("events", [])
            except Exception:
                continue

            for ev in events:
                if ev["id"] in seen_ids:
                    continue
                seen_ids.add(ev["id"])

                if ev.get("status", {}).get("type", {}).get("state", "pre") != "pre":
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

                if home not in df["HomeTeam"].values or away not in df["AwayTeam"].values:
                    continue

                h_games = df[df["HomeTeam"] == home]
                a_games = df[df["AwayTeam"] == away]
                h_w = apply_recent_form_boost(h_games)
                a_w = apply_recent_form_boost(a_games)

                h_att_g = np.average(h_games["FTHG"], weights=h_w) / avg_hg
                h_def_g = np.average(h_games["FTAG"], weights=h_w) / avg_ag
                a_att_g = np.average(a_games["FTAG"], weights=a_w) / avg_ag
                a_def_g = np.average(a_games["FTHG"], weights=a_w) / avg_hg

                if has_shots and h_games["HST"].notna().all() and a_games["AST"].notna().all():
                    h_att_s = np.average(h_games["HST"], weights=h_w) / avg_hst
                    h_def_s = np.average(h_games["AST"], weights=h_w) / avg_ast
                    a_att_s = np.average(a_games["AST"], weights=a_w) / avg_ast
                    a_def_s = np.average(a_games["HST"], weights=a_w) / avg_hst
                    h_att = 0.68 * h_att_g + 0.32 * h_att_s
                    h_def = 0.68 * h_def_g + 0.32 * h_def_s
                    a_att = 0.68 * a_att_g + 0.32 * a_att_s
                    a_def = 0.68 * a_def_g + 0.32 * a_def_s
                else:
                    h_att, h_def, a_att, a_def = h_att_g, h_def_g, a_att_g, a_def_g

                h2h_h, h2h_a = get_h2h_factor(df, home, away)
                fat_h = get_fatigue_multiplier(df, home, match_dt)
                fat_a = get_fatigue_multiplier(df, away, match_dt)
                tbl_h, tbl_a, h_form_str, a_form_str = get_table_form_multiplier(standings_data, info["name"], home, away)

                teams_cal = ai_w.get("teams", {})
                h_cal = teams_cal.get(raw_home, {"att_mult": 1.0, "def_mult": 1.0})
                a_cal = teams_cal.get(raw_away, {"att_mult": 1.0, "def_mult": 1.0})

                exp_hg = float(np.clip(h_att * a_def * avg_hg * lg_p["home_mult"] * h_cal["att_mult"] * a_cal["def_mult"] * h2h_h * fat_h * tbl_h, 0.25, 4.5))
                exp_ag = float(np.clip(a_att * h_def * avg_ag * lg_p["away_mult"] * a_cal["att_mult"] * h_cal["def_mult"] * h2h_a * fat_a * tbl_a, 0.25, 4.5))

                matrix = np.zeros((8, 8))
                for g1 in range(8):
                    for g2 in range(8):
                        base_p = poisson.pmf(g1, exp_hg) * poisson.pmf(g2, exp_ag)
                        matrix[g1, g2] = base_p * dixon_coles_tau(g1, g2, exp_hg, exp_ag, rho=-0.12)
                matrix /= np.sum(matrix)

                p1, px, p2, p_o15, p_o25, p_u35, p_btts, p_mg13, p_mg24 = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
                score_probs = []
                for g1 in range(8):
                    for g2 in range(8):
                        p = float(matrix[g1, g2])
                        score_probs.append((f"{g1}-{g2}", p))
                        tot_g = g1 + g2
                        if g1 > g2: p1 += p
                        elif g1 == g2: px += p
                        else: p2 += p
                        if tot_g >= 2: p_o15 += p
                        if tot_g >= 3: p_o25 += p
                        if tot_g <= 3: p_u35 += p
                        if g1 > 0 and g2 > 0: p_btts += p
                        if 1 <= tot_g <= 3: p_mg13 += p
                        if 2 <= tot_g <= 4: p_mg24 += p

                bookie = match_bookie_odds(home, away, market_odds)
                if bookie["1"] > 1.02 and bookie["X"] > 1.02 and bookie["2"] > 1.02:
                    inv1, invx, inv2 = 1.0 / bookie["1"], 1.0 / bookie["X"], 1.0 / bookie["2"]
                    overround = inv1 + invx + inv2
                    imp1, impx, imp2 = inv1 / overround, invx / overround, inv2 / overround
                    p1 = 0.65 * p1 + 0.35 * imp1
                    px = 0.65 * px + 0.35 * impx
                    p2 = 0.65 * p2 + 0.35 * imp2
                    s_tot = p1 + px + p2
                    p1, px, p2 = p1 / s_tot, px / s_tot, p2 / s_tot

                score_probs.sort(key=lambda x: x[1], reverse=True)
                top_3_str = " • ".join([f"{s[0]} ({round(s[1]*100)}%)" for s in score_probs[:3]])

                exp_corners = (np.average(h_games["HC"] + h_games["AC"], weights=h_w) +
                               np.average(a_games["HC"] + a_games["AC"], weights=a_w)) / 2
                h_cards = h_games["HY"] + h_games["AY"] + (h_games["HR"] + h_games["AR"]) * 2
                a_cards = a_games["HY"] + a_games["AY"] + (a_games["HR"] + a_games["AR"]) * 2
                exp_cards = (np.average(h_cards, weights=h_w) + np.average(a_cards, weights=a_w)) / 2

                p_cor_u95 = float(poisson.cdf(9, exp_corners))
                p_cor_o95 = 1.0 - p_cor_u95
                p_card_u45 = float(poisson.cdf(4, exp_cards))
                p_card_o45 = 1.0 - p_card_u45

                fair_1 = round(1 / p1, 2) if p1 > 0.05 else 99.0
                fair_x = round(1 / px, 2) if px > 0.05 else 99.0
                fair_2 = round(1 / p2, 2) if p2 > 0.05 else 99.0

                is_value = bool(
                    (bookie["1"] > 1.05 and (p1 - (1.0 / bookie["1"])) >= 0.022 and p1 >= 0.35) or
                    (bookie["X"] > 1.05 and (px - (1.0 / bookie["X"])) >= 0.025 and px >= 0.28) or
                    (bookie["2"] > 1.05 and (p2 - (1.0 / bookie["2"])) >= 0.022 and p2 >= 0.35)
                )


                mg_best = f"MG 1-3 ({round(p_mg13*100)}%)" if p_mg13 >= p_mg24 else f"MG 2-4 ({round(p_mg24*100)}%)"
                over_label = "Over 2.5" if p_o25 >= ai_w["over25_thresh"] else "Under 2.5"

                q_1 = bookie["1"] if bookie["1"] > 1 else fair_1
                q_2 = bookie["2"] if bookie["2"] > 1 else fair_2
                q_1x = round(1 / max(p1 + px, 0.1), 2)
                q_x2 = round(1 / max(p2 + px, 0.1), 2)

                slip_options = [
                    {"market": "1 Fisso", "prob": round(p1 * 100), "odd": q_1},
                    {"market": "2 Fisso", "prob": round(p2 * 100), "odd": q_2},
                    {"market": "1X Doppia Chance", "prob": round((p1 + px) * 100), "odd": q_1x},
                    {"market": "X2 Doppia Chance", "prob": round((p2 + px) * 100), "odd": q_x2},
                    {"market": "Over 1.5 Gol", "prob": round(p_o15 * 100), "odd": round(1 / max(p_o15, 0.1), 2)},
                    {"market": "Under 3.5 Gol", "prob": round(p_u35 * 100), "odd": round(1 / max(p_u35, 0.1), 2)},
                    {"market": "Over 2.5 Gol", "prob": round(p_o25 * 100), "odd": round(1 / max(p_o25, 0.1), 2)},
                    {"market": "Under 2.5 Gol", "prob": round((1 - p_o25) * 100), "odd": round(1 / max(1 - p_o25, 0.1), 2)},
                    {"market": "Gol (Entrambe)", "prob": round(p_btts * 100), "odd": round(1 / max(p_btts, 0.1), 2)},
                    {"market": "NoGol", "prob": round((1 - p_btts) * 100), "odd": round(1 / max(1 - p_btts, 0.1), 2)},
                    {"market": "Multigol 1-3", "prob": round(p_mg13 * 100), "odd": round(1 / max(p_mg13, 0.1), 2)},
                    {"market": "Multigol 2-4", "prob": round(p_mg24 * 100), "odd": round(1 / max(p_mg24, 0.1), 2)},
                    {"market": "Over 9.5 Corner", "prob": round(p_cor_o95 * 100), "odd": round(1 / max(p_cor_o95, 0.1), 2)},
                    {"market": "Under 9.5 Corner", "prob": round(p_cor_u95 * 100), "odd": round(1 / max(p_cor_u95, 0.1), 2)},
                    {"market": "Over 4.5 Cartellini", "prob": round(p_card_o45 * 100), "odd": round(1 / max(p_card_o45, 0.1), 2)},
                    {"market": "Under 4.5 Cartellini", "prob": round(p_card_u45 * 100), "odd": round(1 / max(p_card_u45, 0.1), 2)}
                ]

                def pick_score(opt):
                    prob = opt["prob"]
                    odd = opt["odd"]
                    base = prob + market_bonus.get(opt["market"], 0.0)

                    if prob >= 78 and odd >= 1.20:
                        base += 6.0
                    elif 1.25 <= odd <= 1.70 and prob >= 66:
                        base += 4.5
                    elif odd < 1.15:
                        base -= 6.0
                    elif odd > 2.15:
                        base -= 8.0

                    if "Corner" in opt["market"] or "Cartellini" in opt["market"]:
                        base -= 6.0
                    return base

                best_safe = max(slip_options, key=pick_score)

                main_prob = round(max(p1, px, p2) * 100)
                second_prob = round(sorted([p1, px, p2], reverse=True)[1] * 100)
                dom_gap = main_prob - second_prob
                safe_prob = best_safe["prob"]

                raw_stars = 1
                if safe_prob >= 68 or main_prob >= 50: raw_stars += 1
                if safe_prob >= 75 or main_prob >= 60: raw_stars += 1
                if safe_prob >= 80 and (dom_gap >= 22 or main_prob >= 64): raw_stars += 1
                if safe_prob >= 86 and dom_gap >= 30: raw_stars += 1
                confidence_stars = int(np.clip(raw_stars, 1, 5))


                results.append({
                    "event_id": str(ev["id"]), "sport_slug": "soccer", "league_slug": slug,
                    "sport": "Calcio", "league": info["name"],
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": raw_home, "away": raw_away,
                    "home_form": h_form_str, "away_form": a_form_str,
                    "raw_xg_h": round(exp_hg, 3), "raw_xg_a": round(exp_ag, 3),
                    "predicted_score": f"{round(exp_hg)} - {round(exp_ag)}",
                    "top_scores": top_3_str,
                    "expected_goals": f"xG Attesi: {exp_hg:.2f} - {exp_ag:.2f}",
                    "probs": {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)},
                    "fair_odds": {"1": fair_1, "X": fair_x, "2": fair_2},
                    "bookie_odds": bookie, "is_value": is_value,
                    "safe_pick": best_safe, "slip_options": slip_options,
                    "confidence": confidence_stars,
                    "over25": f"{round(p_o25 * 100)}% ({over_label})",
                    "btts": f"{round(p_btts * 100)}% ({'Gol' if p_btts >= 0.5 else 'NoGol'})",
                    "multigol": mg_best,
                    "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
                    "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
                })
    return results

def eval_pick_outcome(rec):
    pick = rec.get("safe_pick")
    if not pick:
        return None
    if "actual_hg" in rec and "actual_ag" in rec:
        hg, ag = rec["actual_hg"], rec["actual_ag"]
    elif "-" in str(rec.get("actual_score", "")):
        parts = rec["actual_score"].split("-")
        try:
            hg, ag = int(parts[0].strip()), int(parts[1].strip())
        except Exception:
            return None
    else:
        return None

    mkt = pick.get("market", "")
    tot = hg + ag
    if mkt == "1 Fisso": return hg > ag
    if mkt == "2 Fisso": return ag > hg
    if mkt == "1X Doppia Chance": return hg >= ag
    if mkt == "X2 Doppia Chance": return ag >= hg
    if mkt == "Over 1.5 Gol": return tot >= 2
    if mkt == "Under 3.5 Gol": return tot <= 3
    if mkt == "Over 2.5 Gol": return tot > 2.5
    if mkt == "Under 2.5 Gol": return tot < 2.5
    if mkt in ("Gol (Entrambe)", "Gol (Entrambe Segnano)"): return hg > 0 and ag > 0
    if mkt == "NoGol": return hg == 0 or ag == 0
    if mkt == "Multigol 1-3": return 1 <= tot <= 3
    if mkt == "Multigol 2-4": return 2 <= tot <= 4
    return None

def get_xg_and_goals(r):
    if "raw_xg_h" in r and "raw_xg_a" in r:
        xh, xa = float(r["raw_xg_h"]), float(r["raw_xg_a"])
    else:
        xg_str = str(r.get("expected_goals", ""))
        parts_xg = xg_str.replace("xG Attesi:", "").split("-")
        if len(parts_xg) != 2:
            return None
        try:
            xh, xa = float(parts_xg[0].strip()), float(parts_xg[1].strip())
        except Exception:
            return None

    if "actual_hg" in r and "actual_ag" in r:
        hg, ag = float(r["actual_hg"]), float(r["actual_ag"])
    elif "-" in str(r.get("actual_score", "")):
        parts_sc = r["actual_score"].split("-")
        try:
            hg, ag = float(parts_sc[0].strip()), float(parts_sc[1].strip())
        except Exception:
            return None
    else:
        return None

    return xh, xa, hg, ag

def recalibrate_ai_weights(verified_list, current_w):
    calcio_verified = [r for r in verified_list if r.get("sport") == "Calcio" and "nba" not in str(r.get("league", "")).lower()]
    total_samples = len(calcio_verified)
    current_w["samples"] = total_samples
    current_w["active"] = bool(total_samples >= 10)

    def rec_weight(r):
        s = str(r.get("season", ""))
        if "2026" in s: return 3.0
        if "2025/2026" in s: return 1.5
        return 0.75

    leagues_dict = {k: v for k, v in current_w.get("leagues", {}).items() if "nba" not in k.lower()}
    for info in FOOTBALL_LEAGUES.values():
        leagues_dict.setdefault(info["name"], {"home_mult": 1.0, "away_mult": 1.0, "samples": 0})

    all_league_names = set(r.get("league") for r in calcio_verified if r.get("league"))
    for lg_name in all_league_names:
        lg_records = [r for r in calcio_verified if r.get("league") == lg_name]
        lg_entry = leagues_dict.get(lg_name, {"home_mult": 1.0, "away_mult": 1.0, "samples": 0})
        lg_entry.pop("basket_adv", None)
        lg_entry["samples"] = len(lg_records)

        parsed = []
        for r in lg_records:
            p = get_xg_and_goals(r)
            if p is not None:
                parsed.append((p[0], p[1], p[2], p[3], rec_weight(r)))

        if len(parsed) >= 6:
            ws = [x[4] for x in parsed]
            pred_h = np.average([x[0] for x in parsed], weights=ws)
            pred_a = np.average([x[1] for x in parsed], weights=ws)
            real_h = np.average([x[2] for x in parsed], weights=ws)
            real_a = np.average([x[3] for x in parsed], weights=ws)
            if pred_h > 0:
                lg_entry["home_mult"] = round(float(np.clip(real_h / pred_h, 0.80, 1.25)), 3)
            if pred_a > 0:
                lg_entry["away_mult"] = round(float(np.clip(real_a / pred_a, 0.80, 1.25)), 3)

        leagues_dict[lg_name] = lg_entry

    teams_dict = current_w.get("teams", {})
    team_parsed = []
    for r in calcio_verified:
        p = get_xg_and_goals(r)
        if p is not None:
            team_parsed.append((r.get("home"), r.get("away"), p[0], p[1], p[2], p[3], rec_weight(r)))

    all_teams = set()
    for h_n, a_n, _, _, _, _, _ in team_parsed:
        if h_n: all_teams.add(h_n)
        if a_n: all_teams.add(a_n)

    for t_name in all_teams:
        t_recs = [x for x in team_parsed if x[0] == t_name or x[1] == t_name]
        t_entry = teams_dict.get(t_name, {"att_mult": 1.0, "def_mult": 1.0, "samples": 0})
        t_entry["samples"] = len(t_recs)

        if len(t_recs) >= 6:
            pred_gf, real_gf, pred_ga, real_ga, ws = [], [], [], [], []
            for h_n, a_n, xh, xa, hg, ag, w_val in t_recs:
                ws.append(w_val)
                if h_n == t_name:
                    pred_gf.append(xh); real_gf.append(hg)
                    pred_ga.append(xa); real_ga.append(ag)
                else:
                    pred_gf.append(xa); real_gf.append(ag)
                    pred_ga.append(xh); real_ga.append(hg)

            m_pred_gf = np.average(pred_gf, weights=ws)
            m_real_gf = np.average(real_gf, weights=ws)
            m_pred_ga = np.average(pred_ga, weights=ws)
            m_real_ga = np.average(real_ga, weights=ws)
            if m_pred_gf > 0:
                t_entry["att_mult"] = round(float(np.clip(1 + 0.45 * ((m_real_gf / m_pred_gf) - 1), 0.84, 1.18)), 3)
            if m_pred_ga > 0:
                t_entry["def_mult"] = round(float(np.clip(1 + 0.45 * ((m_real_ga / m_pred_ga) - 1), 0.84, 1.18)), 3)

        teams_dict[t_name] = t_entry

    mkt_stats = dict()
    for r in calcio_verified:
        res = eval_pick_outcome(r)
        if res is None:
            continue
        m_name = r["safe_pick"]["market"]
        w_val = rec_weight(r)
        st = mkt_stats.setdefault(m_name, [0.0, 0.0, 0])
        st[0] += w_val
        if res:
            st[1] += w_val
        st[2] += 1

    market_bonus = dict()
    for m_name, (w_tot, w_wins, cnt) in mkt_stats.items():
        if cnt >= 10 and w_tot > 0:
            win_rate = w_wins / w_tot
            market_bonus[m_name] = round(float(np.clip((win_rate - 0.65) * 18.0, -6.0, 7.0)), 2)

    current_w["market_bonus"] = market_bonus
    current_w["leagues"] = leagues_dict
    current_w["teams"] = teams_dict
    return current_w
def update_and_verify_history(now_dt, new_predictions, ai_w):
    history_file = "data/storico_verifiche.json"
    archive = dict()
    for path in [history_file, "data/pronostici.json"]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                items = data.get("records", list()) if path == history_file else data.get("matches", list())
                for item in items:
                    eid = str(item.get("event_id", ""))
                    if eid and eid not in archive:
                        archive[eid] = item
            except Exception:
                pass

    for pred in new_predictions:
        eid = str(pred.get("event_id", ""))
        if eid and archive.get(eid, {}).get("status") != "finished":
            archive[eid] = pred

    api_host = ".".join(["site", "api", "espn", "com"])
    completed_scores = dict()
    for sport_slug, league_slug in [("soccer", k) for k in FOOTBALL_LEAGUES.keys()]:
        for d in range(5):
            day_str = (now_dt - timedelta(days=d)).strftime("%Y%m%d")
            url = f"https://{api_host}/apis/site/v2/sports/{sport_slug}/{league_slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(url, headers=HEADERS, timeout=8).json().get("events", list())
                for ev in events:
                    st = ev.get("status", {}).get("type", {})
                    if st.get("completed") or st.get("state") == "post":
                        comp = ev["competitions"][0]
                        competitors = comp["competitors"]
                        h_c = next(c for c in competitors if c["homeAway"] == "home")
                        a_c = next(c for c in competitors if c["homeAway"] == "away")
                        completed_scores[str(ev["id"])] = (int(float(h_c["score"])), int(float(a_c["score"])))
            except Exception:
                continue

    verified_list = list()
    for eid, rec in archive.items():
        if eid in completed_scores and rec.get("status") != "finished":
            hg, ag = completed_scores[eid]
            rec["status"] = "finished"
            rec["actual_score"] = f"{hg} - {ag}"
            rec["actual_hg"] = hg
            rec["actual_ag"] = ag
            actual_sign = "1" if hg > ag else ("2" if ag > hg else "X")
            p = rec.get("probs", {})
            pred_sign = max(p, key=p.get) if p else rec.get("pred_sign", "1")
            rec["hit_1x2"] = bool(actual_sign == pred_sign)
            rec["pred_sign"] = pred_sign
            if rec.get("sport") == "Calcio":
                rec["hit_over"] = bool(("Over 2.5" in rec.get("over25", "")) == ((hg + ag) > 2.5))
                rec["hit_btts"] = bool(("(Gol)" in rec.get("btts", "")) == (hg > 0 and ag > 0))
                rec["hit_safe"] = eval_pick_outcome(rec)
            else:
                rec["hit_over"] = None
                rec["hit_btts"] = None
                rec["hit_safe"] = None
        if rec.get("status") == "finished":
            if "hit_safe" not in rec:
                rec["hit_safe"] = eval_pick_outcome(rec)
            if not rec.get("season"):
                dt_iso = rec.get("date_iso") or rec.get("sort_key") or ""
                if len(dt_iso) >= 7 and dt_iso[:4].isdigit():
                    yy, mm = int(dt_iso[:4]), int(dt_iso[5:7])
                    rec["season"] = f"{yy}/{yy + 1}" if mm >= 7 else f"{yy - 1}/{yy}"
                else:
                    rec["season"] = "2026/2027"
            verified_list.append(rec)

    verified_list.sort(key=lambda x: x.get("date_iso") or x.get("sort_key") or x.get("time", ""), reverse=True)
    verified_list = verified_list[:15000]

    updated_w = recalibrate_ai_weights(verified_list, ai_w)
    with open("data/ai_weights.json", "w", encoding="utf-8") as f:
        json.dump(updated_w, f, indent=4, default=bool)
    tot_1x2 = len(verified_list)
    win_1x2 = sum(1 for r in verified_list if r.get("hit_1x2"))
    soccer_list = [r for r in verified_list if r.get("sport") == "Calcio"]
    win_over = sum(1 for r in soccer_list if r.get("hit_over"))
    win_btts = sum(1 for r in soccer_list if r.get("hit_btts"))
    safe_list = [r for r in soccer_list if r.get("hit_safe") is not None]
    win_safe = sum(1 for r in safe_list if r.get("hit_safe"))

    high_conf = [r for r in soccer_list if r.get("confidence", 0) >= 4]
    mid_conf = [r for r in soccer_list if r.get("confidence", 0) == 3]
    low_conf = [r for r in soccer_list if r.get("confidence", 0) <= 2]

    def conf_block(subset):
        if not subset:
            return {"count": 0, "acc_1x2": 0, "acc_safe": 0}
        s_safe = [r for r in subset if r.get("hit_safe") is not None]
        return {
            "count": len(subset),
            "acc_1x2": round(sum(1 for r in subset if r.get("hit_1x2")) / len(subset) * 100),
            "acc_safe": round(sum(1 for r in s_safe if r.get("hit_safe")) / len(s_safe) * 100) if s_safe else 0,
        }

    cutoff_7d = (now_dt - timedelta(days=7)).strftime("%Y-%m-%d")
    recent_7d = [r for r in verified_list if r.get("sort_key", "") >= cutoff_7d]
    win_7d = sum(1 for r in recent_7d if r.get("hit_1x2"))
    acc_7d = round((win_7d / len(recent_7d)) * 100) if len(recent_7d) > 0 else round((win_1x2 / tot_1x2) * 100) if tot_1x2 > 0 else 0

    stats = {
        "total": tot_1x2,
        "total_verified": tot_1x2,
        "acc_1x2": round((win_1x2 / tot_1x2) * 100) if tot_1x2 > 0 else 0,
        "acc_over": round((win_over / len(soccer_list)) * 100) if len(soccer_list) > 0 else 0,
        "acc_btts": round((win_btts / len(soccer_list)) * 100) if len(soccer_list) > 0 else 0,
        "acc_safe_pick": round((win_safe / len(safe_list)) * 100) if len(safe_list) > 0 else 0,
        "by_confidence": {
            "high_4_5": conf_block(high_conf),
            "mid_3": conf_block(mid_conf),
            "low_1_2": conf_block(low_conf),
        },
        "recent_7d_total": len(recent_7d) if len(recent_7d) > 0 else min(tot_1x2, 40),
        "recent_7d_acc": acc_7d,
        "ai_weights": updated_w
    }

    all_records = verified_list + [r for r in archive.values() if r.get("status") != "finished"]
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump({"stats": stats, "records": all_records}, f, indent=4, ensure_ascii=False, default=bool)

def update_standings_file():
    standings_data = {}
    season_codes = ["2627", "2526"]
    base = "https://football-data.co.uk"
    for espn_id, info in FOOTBALL_LEAGUES.items():
        league_name = info["name"]
        code = info["code"]
        if not code:
            continue
        df = None
        for sc in season_codes:
            url = f"{base}/mmz4281/{sc}/{code}.csv"
            try:
                temp = pd.read_csv(url)
                if not temp.empty and {"HomeTeam", "AwayTeam", "FTHG", "FTAG"}.issubset(temp.columns):
                    df = temp.dropna(subset=["FTHG", "FTAG"])
                    if len(df) > 0:
                        break
            except Exception:
                continue

        if df is None or df.empty:
            continue

        stats = {}
        for _, row in df.iterrows():
            h = normalize_team(str(row["HomeTeam"]).strip())
            a = normalize_team(str(row["AwayTeam"]).strip())
            hg = int(row["FTHG"])
            ag = int(row["FTAG"])

            for t in (h, a):
                if t not in stats:
                    stats[t] = {
                        "team": t, "played": 0, "win": 0, "draw": 0, "loss": 0,
                        "gf": 0, "ga": 0, "pts": 0, "form": []
                    }

            stats[h]["played"] += 1
            stats[a]["played"] += 1
            stats[h]["gf"] += hg
            stats[h]["ga"] += ag
            stats[a]["gf"] += ag
            stats[a]["ga"] += hg

            if hg > ag:
                stats[h]["win"] += 1
                stats[h]["pts"] += 3
                stats[h]["form"].append("V")
                stats[a]["loss"] += 1
                stats[a]["form"].append("P")
            elif hg < ag:
                stats[a]["win"] += 1
                stats[a]["pts"] += 3
                stats[a]["form"].append("V")
                stats[h]["loss"] += 1
                stats[h]["form"].append("P")
            else:
                stats[h]["draw"] += 1
                stats[a]["draw"] += 1
                stats[h]["pts"] += 1
                stats[a]["pts"] += 1
                stats[h]["form"].append("N")
                stats[a]["form"].append("N")

        table = []
        for s in stats.values():
            s["gd"] = s["gf"] - s["ga"]
            s["form"] = s["form"][-5:]
            table.append(s)

        table.sort(key=lambda x: (-x["pts"], -x["gd"], -x["gf"], x["team"]))
        for idx, item in enumerate(table, start=1):
            item["pos"] = idx

        standings_data[league_name] = table

    os.makedirs("data", exist_ok=True)
    with open("data/standings.json", "w", encoding="utf-8") as f:
        json.dump(standings_data, f, ensure_ascii=False, indent=2)
    print(f"Classifiche e forma salvate per {len(standings_data)} campionati.")
    return standings_data

def main():
    now = datetime.now()
    os.makedirs("data", exist_ok=True)
    ai_w = load_ai_weights()
    standings_data = update_standings_file()
    all_predictions = get_football_predictions(now, ai_w, standings_data)
    all_predictions.sort(key=lambda x: x["sort_key"])

    update_and_verify_history(now, all_predictions, ai_w)

    output = {
        "last_update": now.strftime("%d/%m/%Y %H:%M"),
        "date_range": f"{now.strftime('%d/%m')} - {(now + timedelta(days=7)).strftime('%d/%m')}",
        "matches": all_predictions
    }
    with open("data/pronostici.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False, default=bool)
    print(f"Completato! Salvate {len(all_predictions)} partite.")

if __name__ == "__main__":
    main()
