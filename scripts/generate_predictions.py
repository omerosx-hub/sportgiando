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
    "ned.1": {"name": "Eredivisie", "code": "N1", "odds_key": "soccer_netherlands_eredivisie"}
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
    odds_list = list()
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
            bms = ev.get("bookmakers", list())
            if not bms:
                continue
            mkts = bms[0].get("markets", list())
            if not mkts:
                continue
            outcomes = mkts[0].get("outcomes", list())
            o1, ox, o2 = 0.0, 0.0, 0.0
            for out in outcomes:
                if out["name"] == h_team: o1 = float(out["price"])
                elif out["name"] == a_team: o2 = float(out["price"])
                elif out["name"].lower() == "draw": ox = float(out["price"])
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
    default_w = {"active": False, "samples": 0, "over25_thresh": 0.50, "leagues": dict(), "market_bonus": dict()}
    if os.path.exists("data/ai_weights.json"):
        try:
            with open("data/ai_weights.json", "r", encoding="utf-8") as f:
                saved = json.load(f)
                default_w.update(saved)
                if "leagues" not in default_w or not isinstance(default_w["leagues"], dict):
                    default_w["leagues"] = dict()
                if "market_bonus" not in default_w or not isinstance(default_w["market_bonus"], dict):
                    default_w["market_bonus"] = dict()
        except:
            pass
    return default_w

def get_league_params(ai_w, league_name):
    lg = ai_w.get("leagues", dict()).get(league_name, dict())
    return {
        "home_mult": lg.get("home_mult", 1.0),
        "away_mult": lg.get("away_mult", 1.0),
        "basket_adv": lg.get("basket_adv", 1.5),
        "samples": lg.get("samples", 0)
    }

def load_historical_football(code, now_dt):
    seasons = ["2627", "2526", "2425"]
    base_weights = [0.55, 0.30, 0.15]
    dfs = list()
    host = ".".join(["www", "football-data", "co", "uk"])
    for idx, s in enumerate(seasons):
        url = f"https://{host}/mmz4281/{s}/{code}.csv"
        try:
            df = pd.read_csv(url, encoding='latin1')
            base_cols = ['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG']
            opt_cols = ['Date', 'HST', 'AST', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR']
            keep = [c for c in base_cols + opt_cols if c in df.columns]
            df = df[keep].dropna(subset=base_cols)
            if df.empty:
                continue
            for c in ['HC', 'AC', 'HY', 'AY', 'HR', 'AR']:
                if c not in df.columns:
                    df[c] = 4.5 if c in ['HC', 'AC'] else (2.0 if c in ['HY', 'AY'] else 0.1)
                else:
                    df[c] = df[c].fillna(df[c].median() if not df[c].dropna().empty else 0)

            if 'Date' in df.columns:
                parsed_dates = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce')
                days_ago = (now_dt - parsed_dates).dt.days.fillna(120 + idx * 365).clip(lower=0)
                decay_w = np.exp(-0.0032 * days_ago) * (1.0 if idx == 0 else (0.65 if idx == 1 else 0.40))
                df['Weight'] = np.clip(decay_w, 0.08, 1.0)
            else:
                df['Weight'] = base_weights[idx]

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
        w[current_indices[-6:]] *= 1.35
    return w
def get_h2h_factor(df, home, away):
    h2h = df[((df['HomeTeam'] == home) & (df['AwayTeam'] == away)) |
             ((df['HomeTeam'] == away) & (df['AwayTeam'] == home))]
    if len(h2h) < 2:
        return 1.0, 1.0
    last_h2h = h2h.tail(5)
    h_goals, a_goals = list(), list()
    for _, r in last_h2h.iterrows():
        if r['HomeTeam'] == home:
            h_goals.append(r['FTHG'])
            a_goals.append(r['FTAG'])
        else:
            h_goals.append(r['FTAG'])
            a_goals.append(r['FTHG'])
    avg_h_all = max(df['FTHG'].mean(), 0.5)
    avg_a_all = max(df['FTAG'].mean(), 0.5)
    f_h = np.clip(0.85 + 0.15 * (np.mean(h_goals) / avg_h_all), 0.88, 1.15)
    f_a = np.clip(0.85 + 0.15 * (np.mean(a_goals) / avg_a_all), 0.88, 1.15)
    return float(f_h), float(f_a)

def get_fatigue_multiplier(df, team, match_dt):
    if 'Date' not in df.columns:
        return 1.0
    t_games = df[(df['HomeTeam'] == team) | (df['AwayTeam'] == team)].copy()
    if t_games.empty:
        return 1.0
    dates = pd.to_datetime(t_games['Date'], dayfirst=True, errors='coerce').dropna()
    past_dates = dates[dates < match_dt]
    if past_dates.empty:
        return 1.0
    rest_days = (match_dt - past_dates.max()).days
    if rest_days <= 2:
        return 0.92
    elif rest_days == 3:
        return 0.96
    return 1.0
def dixon_coles_tau(g1, g2, lam, mu, rho=-0.11):
    if g1 == 0 and g2 == 0:
        return max(0.0, 1.0 - lam * mu * rho)
    elif g1 == 0 and g2 == 1:
        return max(0.0, 1.0 + lam * rho)
    elif g1 == 1 and g2 == 0:
        return max(0.0, 1.0 + mu * rho)
    elif g1 == 1 and g2 == 1:
        return max(0.0, 1.0 - rho)
    return 1.0

def get_football_predictions(now_dt, ai_w):
    results = list()
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/soccer"
    seen_ids = set()
    market_bonus = ai_w.get("market_bonus", dict())

    for slug, info in FOOTBALL_LEAGUES.items():
        df = load_historical_football(info["code"], now_dt)
        if df.empty:
            continue

        lg_p = get_league_params(ai_w, info["name"])
        market_odds = fetch_market_odds(info["odds_key"])
        avg_hg = np.average(df['FTHG'], weights=df['Weight'])
        avg_ag = np.average(df['FTAG'], weights=df['Weight'])

        has_shots = ('HST' in df.columns and 'AST' in df.columns and
                     df['HST'].notna().sum() > 20 and df['AST'].notna().sum() > 20)
        if has_shots:
            df_shots = df.dropna(subset=['HST', 'AST'])
            avg_hst = max(np.average(df_shots['HST'], weights=df_shots['Weight']), 1.0)
            avg_ast = max(np.average(df_shots['AST'], weights=df_shots['Weight']), 1.0)

        for i in range(8):
            day_str = (now_dt + timedelta(days=i)).strftime("%Y%m%d")
            url = f"{base_url}/{slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(url, headers=HEADERS, timeout=10).json().get("events", list())
            except:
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

                if home not in df['HomeTeam'].values or away not in df['AwayTeam'].values:
                    continue

                h_games = df[df['HomeTeam'] == home]
                a_games = df[df['AwayTeam'] == away]
                h_w = apply_recent_form_boost(h_games)
                a_w = apply_recent_form_boost(a_games)

                h_att_g = np.average(h_games['FTHG'], weights=h_w) / avg_hg
                h_def_g = np.average(h_games['FTAG'], weights=h_w) / avg_ag
                a_att_g = np.average(a_games['FTAG'], weights=a_w) / avg_ag
                a_def_g = np.average(a_games['FTHG'], weights=a_w) / avg_hg

                if has_shots and h_games['HST'].notna().all() and a_games['AST'].notna().all():
                    h_att_s = np.average(h_games['HST'], weights=h_w) / avg_hst
                    h_def_s = np.average(h_games['AST'], weights=h_w) / avg_ast
                    a_att_s = np.average(a_games['AST'], weights=a_w) / avg_ast
                    a_def_s = np.average(a_games['HST'], weights=a_w) / avg_hst
                    h_att = 0.70 * h_att_g + 0.30 * h_att_s
                    h_def = 0.70 * h_def_g + 0.30 * h_def_s
                    a_att = 0.70 * a_att_g + 0.30 * a_att_s
                    a_def = 0.70 * a_def_g + 0.30 * a_def_s
                else:
                    h_att, h_def, a_att, a_def = h_att_g, h_def_g, a_att_g, a_def_g

                h2h_h, h2h_a = get_h2h_factor(df, home, away)
                fat_h = get_fatigue_multiplier(df, home, match_dt)
                fat_a = get_fatigue_multiplier(df, away, match_dt)

                exp_hg = float(np.clip(h_att * a_def * avg_hg * lg_p["home_mult"] * h2h_h * fat_h, 0.25, 4.5))
                exp_ag = float(np.clip(a_att * h_def * avg_ag * lg_p["away_mult"] * h2h_a * fat_a, 0.25, 4.5))


                # Matrice Poisson + correzione Dixon-Coles
                matrix = np.zeros((8, 8))
                for g1 in range(8):
                    for g2 in range(8):
                        base_p = poisson.pmf(g1, exp_hg) * poisson.pmf(g2, exp_ag)
                        matrix[g1, g2] = base_p * dixon_coles_tau(g1, g2, exp_hg, exp_ag, rho=-0.11)
                matrix /= np.sum(matrix)

                p1, px, p2, p_o25, p_btts, p_mg13, p_mg24 = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
                score_probs = list()
                for g1 in range(8):
                    for g2 in range(8):
                        p = float(matrix[g1, g2])
                        score_probs.append((f"{g1}-{g2}", p))
                        tot_g = g1 + g2
                        if g1 > g2: p1 += p
                        elif g1 == g2: px += p
                        else: p2 += p
                        if tot_g > 2.5: p_o25 += p
                        if g1 > 0 and g2 > 0: p_btts += p
                        if 1 <= tot_g <= 3: p_mg13 += p
                        if 2 <= tot_g <= 4: p_mg24 += p

                score_probs.sort(key=lambda x: x[1], reverse=True)
                top_3_str = " • ".join([f"{s[0]} ({round(s[1]*100)}%)" for s in score_probs[:3]])

                exp_corners = (np.average(h_games['HC'] + h_games['AC'], weights=h_w) +
                               np.average(a_games['HC'] + a_games['AC'], weights=a_w)) / 2
                h_cards = h_games['HY'] + h_games['AY'] + (h_games['HR'] + h_games['AR']) * 2
                a_cards = a_games['HY'] + a_games['AY'] + (a_games['HR'] + a_games['AR']) * 2
                exp_cards = (np.average(h_cards, weights=h_w) + np.average(a_cards, weights=a_w)) / 2

                p_cor_u95 = float(poisson.cdf(9, exp_corners))
                p_cor_o95 = 1.0 - p_cor_u95
                p_card_u45 = float(poisson.cdf(4, exp_cards))
                p_card_o45 = 1.0 - p_card_u45

                bookie = match_bookie_odds(home, away, market_odds)
                fair_1 = round(1 / p1, 2) if p1 > 0.05 else 99.0
                fair_x = round(1 / px, 2) if px > 0.05 else 99.0
                fair_2 = round(1 / p2, 2) if p2 > 0.05 else 99.0

                # Edge reale rispetto alla quota del bookmaker (almeno +4% di vantaggio)
                is_value = bool(
                    (bookie["1"] > 1.05 and (p1 - (1.0 / bookie["1"])) >= 0.04 and p1 >= 0.34) or
                    (bookie["X"] > 1.05 and (px - (1.0 / bookie["X"])) >= 0.04 and px >= 0.30) or
                    (bookie["2"] > 1.05 and (p2 - (1.0 / bookie["2"])) >= 0.04 and p2 >= 0.34)
                )

                mg_best = f"MG 1-3 ({round(p_mg13*100)}%)" if p_mg13 >= p_mg24 else f"MG 2-4 ({round(p_mg24*100)}%)"
                over_label = 'Over 2.5' if p_o25 >= ai_w["over25_thresh"] else 'Under 2.5'

                q_1 = bookie["1"] if bookie["1"] > 1 else fair_1
                q_2 = bookie["2"] if bookie["2"] > 1 else fair_2

                slip_options = [
                    {"market": "1 Fisso", "prob": round(p1 * 100), "odd": q_1},
                    {"market": "2 Fisso", "prob": round(p2 * 100), "odd": q_2},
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
                    base = opt["prob"] + market_bonus.get(opt["market"], 0.0)
                    if "Corner" in opt["market"] or "Cartellini" in opt["market"]:
                        base -= 4.0
                    return base

                best_safe = max(slip_options, key=pick_score)

                sorted_opts = sorted(slip_options, key=pick_score, reverse=True)
                gap = sorted_opts[0]["prob"] - sorted_opts[1]["prob"]
                p_top = best_safe["prob"]
                main_prob = round(max(p1, px, p2) * 100)
                second_prob = round(sorted([p1, px, p2], reverse=True)[1] * 100)
                dom_gap = main_prob - second_prob
                raw_stars = (
                    1
                    + (1 if main_prob >= 45 else 0)
                    + (1 if main_prob >= 55 else 0)
                    + (1 if main_prob >= 66 else 0)
                    + (1 if (main_prob >= 60 and dom_gap >= 22) else 0)
                )
                confidence_stars = int(np.clip(raw_stars, 1, 5))



                results.append({
                    "event_id": str(ev["id"]), "sport_slug": "soccer", "league_slug": slug,
                    "sport": "Calcio", "league": info["name"],
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": raw_home, "away": raw_away,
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

def load_3yr_basketball_stats(api_host, slug, now_dt):
    seasons = [2027, 2026, 2025] if slug == "nba" else [2026, 2025, 2024]
    weights = [0.55, 0.30, 0.15]
    raw_stats = dict()
    for idx, yr in enumerate(seasons):
        url = f"https://{api_host}/apis/v2/sports/basketball/{slug}/standings?season={yr}"
        try:
            st_data = requests.get(url, headers=HEADERS, timeout=10).json()
            for child in st_data.get("children", list()):
                for entry in child.get("standings", {}).get("entries", list()):
                    t_name = entry["team"]["displayName"]
                    s_map = {s["name"]: float(s["value"]) for s in entry.get("stats", list()) if "value" in s}
                    if "avgPointsFor" in s_map and "avgPointsAgainst" in s_map:
                        raw_stats.setdefault(t_name, list()).append((s_map["avgPointsFor"], s_map["avgPointsAgainst"], weights[idx]))
        except:
            continue

    # Forma recente delle ultime partite concluse (ultimi 10 giorni)
    recent_pts = dict()
    last_played = dict()
    sb_base = f"https://{api_host}/apis/site/v2/sports/basketball/{slug}/scoreboard"
    for d in range(1, 11):
        day_dt = now_dt - timedelta(days=d)
        day_str = day_dt.strftime("%Y%m%d")
        try:
            evs = requests.get(f"{sb_base}?dates={day_str}", headers=HEADERS, timeout=8).json().get("events", list())
            for ev in evs:
                st = ev.get("status", {}).get("type", {})
                if st.get("completed") or st.get("state") == "post":
                    comps = ev["competitions"][0]["competitors"]
                    h_c = next(c for c in comps if c["homeAway"] == "home")
                    a_c = next(c for c in comps if c["homeAway"] == "away")
                    hn, an = h_c["team"]["displayName"], a_c["team"]["displayName"]
                    hs, as_ = float(h_c["score"]), float(a_c["score"])
                    recent_pts.setdefault(hn, list()).append((hs, as_))
                    recent_pts.setdefault(an, list()).append((as_, hs))
                    if hn not in last_played: last_played[hn] = day_dt
                    if an not in last_played: last_played[an] = day_dt
        except:
            continue


    weighted_stats = dict()
    for t_name, records in raw_stats.items():
        base_ppg = np.average([r[0] for r in records], weights=[r[2] for r in records])
        base_oppg = np.average([r[1] for r in records], weights=[r[2] for r in records])
        rec_list = recent_pts.get(t_name, list())[:5]
        if len(rec_list) >= 2:
            rec_ppg = np.mean([x[0] for x in rec_list])
            rec_oppg = np.mean([x[1] for x in rec_list])
            final_ppg = 0.65 * base_ppg + 0.35 * rec_ppg
            final_oppg = 0.65 * base_oppg + 0.35 * rec_oppg
        else:
            final_ppg, final_oppg = base_ppg, base_oppg
        weighted_stats[t_name] = {"ppg": final_ppg, "oppg": final_oppg, "last_dt": last_played.get(t_name)}
    return weighted_stats

def get_basketball_predictions(now_dt, ai_w):
    results = list()
    leagues = [("NBA", "nba", "basketball_nba", 226.5), ("WNBA", "wnba", "basketball_wnba", 164.5)]
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/basketball"
    seen_ids = set()

    for league_name, slug, odds_key, ref_line in leagues:
        default_pts = 113.0 if slug == "nba" else 82.0
        lg_p = get_league_params(ai_w, league_name)
        team_stats = load_3yr_basketball_stats(api_host, slug, now_dt)
        market_odds = fetch_market_odds(odds_key)

        for i in range(8):
            day_str = (now_dt + timedelta(days=i)).strftime("%Y%m%d")
            sb_url = f"{base_url}/{slug}/scoreboard?dates={day_str}"
            try:
                events = requests.get(sb_url, headers=HEADERS, timeout=10).json().get("events", list())
            except:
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

                home_name = home_c["team"]["displayName"]
                away_name = away_c["team"]["displayName"]
                match_dt = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M")

                h_st = team_stats.get(home_name, {"ppg": default_pts, "oppg": default_pts})
                a_st = team_stats.get(away_name, {"ppg": default_pts, "oppg": default_pts})

                b2b_h = -3.5 if (h_st.get("last_dt") and (match_dt - h_st["last_dt"]).days <= 1) else 0.0
                b2b_a = -3.5 if (a_st.get("last_dt") and (match_dt - a_st["last_dt"]).days <= 1) else 0.0

                adv = lg_p["basket_adv"]
                exp_home = (h_st["ppg"] + a_st["oppg"]) / 2 + adv + b2b_h
                exp_away = (a_st["ppg"] + h_st["oppg"]) / 2 - adv + b2b_a

                adv = lg_p["basket_adv"]
                exp_home = (h_st["ppg"] + a_st["oppg"]) / 2 + adv
                exp_away = (a_st["ppg"] + h_st["oppg"]) / 2 - adv
                diff = exp_home - exp_away
                tot_pts = exp_home + exp_away

                prob_1 = round(100 / (1 + np.exp(-0.15 * diff)))
                prob_2 = 100 - prob_1

                ou_diff = tot_pts - ref_line
                p_over_pts = round(100 / (1 + np.exp(-0.18 * ou_diff)))
                ou_label = f"Over {ref_line} ({p_over_pts}%)" if p_over_pts >= 50 else f"Under {ref_line} ({100 - p_over_pts}%)"

                bookie = match_bookie_odds(home_name, away_name, market_odds)
                fair_1 = round(100 / max(prob_1, 5), 2)
                fair_2 = round(100 / max(prob_2, 5), 2)
                is_value = bool(
                    (bookie["1"] > 1.05 and ((prob_1 / 100.0) - (1.0 / bookie["1"])) >= 0.04 and prob_1 >= 52) or
                    (bookie["2"] > 1.05 and ((prob_2 / 100.0) - (1.0 / bookie["2"])) >= 0.04 and prob_2 >= 52)
                )

                q_1 = bookie["1"] if bookie["1"] > 1 else fair_1
                q_2 = bookie["2"] if bookie["2"] > 1 else fair_2
                slip_options = [
                    {"market": f"Vincente {home_name}", "prob": prob_1, "odd": q_1},
                    {"market": f"Vincente {away_name}", "prob": prob_2, "odd": q_2},
                    {"market": f"Over {ref_line} Punti", "prob": p_over_pts, "odd": round(100 / max(p_over_pts, 10), 2)},
                    {"market": f"Under {ref_line} Punti", "prob": 100 - p_over_pts, "odd": round(100 / max(100 - p_over_pts, 10), 2)}
                ]
                best_safe = max(slip_options, key=lambda x: x["prob"])
				
                p_b = best_safe["prob"]
                main_b_prob = max(prob_1, prob_2)
                b_stars = int(np.clip(
                    1
                    + (1 if main_b_prob >= 56 else 0)
                    + (1 if main_b_prob >= 64 else 0)
                    + (1 if main_b_prob >= 73 else 0)
                    + (1 if (main_b_prob >= 70 and abs(diff) >= 9.0) else 0),
                    1, 5
                ))


                results.append({
                    "event_id": str(ev["id"]), "sport_slug": "basketball", "league_slug": slug,
                    "sport": "Basket", "league": league_name,
                    "sort_key": match_dt.strftime("%Y-%m-%d %H:%M"),
                    "time": match_dt.strftime("%d/%m %H:%M"),
                    "home": home_name, "away": away_name,
                    "predicted_score": f"{round(exp_home)} - {round(exp_away)}",
                    "top_scores": f"Margine atteso: {diff:+.1f} pt",
                    "expected_goals": f"Totale Punti: {tot_pts:.1f}",
                    "probs": {"1": prob_1, "X": 0, "2": prob_2},
                    "fair_odds": {"1": fair_1, "X": 0, "2": fair_2},
                    "bookie_odds": bookie, "is_value": is_value,
                    "safe_pick": best_safe, "slip_options": slip_options,
                    "confidence": b_stars,
                    "over25": ou_label,
                    "btts": f"Scarto: {abs(diff):.1f} pt",
                    "multigol": f"Linea O/U {ref_line}",
                    "corners": f"Offesa: {h_st['ppg']:.1f} / {a_st['ppg']:.1f}",
                    "cards": f"Handicap: {home_c['team']['abbreviation']} {-diff:+.1f}"
                })
    return results

def eval_pick_outcome(rec):
    pick = rec.get("safe_pick")
    if not pick or "actual_hg" not in rec or "actual_ag" not in rec:
        return None
    mkt = pick.get("market", "")
    hg, ag = rec["actual_hg"], rec["actual_ag"]
    tot = hg + ag
    if mkt == "1 Fisso": return hg > ag
    if mkt == "2 Fisso": return ag > hg
    if mkt == "Over 2.5 Gol": return tot > 2.5
    if mkt == "Under 2.5 Gol": return tot < 2.5
    if mkt == "Gol (Entrambe)": return hg > 0 and ag > 0
    if mkt == "NoGol": return hg == 0 or ag == 0
    if mkt == "Multigol 1-3": return 1 <= tot <= 3
    if mkt == "Multigol 2-4": return 2 <= tot <= 4
    return None
def recalibrate_ai_weights(verified_list, current_w):
    total_samples = len(verified_list)
    current_w["samples"] = total_samples
    current_w["active"] = bool(total_samples >= 10)
    leagues_dict = current_w.get("leagues", dict())

    all_league_names = set(r.get("league") for r in verified_list if r.get("league"))
    for lg_name in all_league_names:
        lg_records = [r for r in verified_list if r.get("league") == lg_name]
        lg_entry = leagues_dict.get(lg_name, {"home_mult": 1.0, "away_mult": 1.0, "basket_adv": 1.5, "samples": 0})
        lg_entry["samples"] = len(lg_records)

        if len(lg_records) >= 6:
            if lg_records[0].get("sport") == "Calcio":
                xg_recs = [r for r in lg_records if "raw_xg_h" in r and "actual_hg" in r]
                if len(xg_recs) >= 6:
                    pred_h = np.mean([r["raw_xg_h"] for r in xg_recs])
                    real_h = np.mean([r["actual_hg"] for r in xg_recs])
                    pred_a = np.mean([r["raw_xg_a"] for r in xg_recs])
                    real_a = np.mean([r["actual_ag"] for r in xg_recs])
                    if pred_h > 0:
                        lg_entry["home_mult"] = round(float(np.clip(lg_entry["home_mult"] * (1 + 0.18 * ((real_h / pred_h) - 1)), 0.80, 1.20)), 3)
                    if pred_a > 0:
                        lg_entry["away_mult"] = round(float(np.clip(lg_entry["away_mult"] * (1 + 0.18 * ((real_a / pred_a) - 1)), 0.80, 1.20)), 3)
            else:
                b_recs = [r for r in lg_records if "actual_hg" in r]
                if len(b_recs) >= 6:
                    avg_margin = np.mean([r["actual_hg"] - r["actual_ag"] for r in b_recs])
                    target_adv = np.clip(avg_margin / 2.0, 0.5, 3.8)
                    lg_entry["basket_adv"] = round(float(lg_entry["basket_adv"] + 0.18 * (target_adv - lg_entry["basket_adv"])), 2)

        leagues_dict[lg_name] = lg_entry

    # Auto-ranking mercati basato sulle performance storiche reali
    mkt_stats = dict()
    for r in verified_list:
        if r.get("sport") != "Calcio":
            continue
        res = eval_pick_outcome(r)
        if res is None:
            continue
        m_name = r["safe_pick"]["market"]
        st = mkt_stats.setdefault(m_name, [0, 0])
        st[0] += 1
        if res:
            st[1] += 1

    market_bonus = dict()
    for m_name, (cnt, wins) in mkt_stats.items():
        if cnt >= 5:
            win_rate = wins / cnt
            market_bonus[m_name] = round(float(np.clip((win_rate - 0.60) * 15.0, -5.0, 6.0)), 2)

    current_w["market_bonus"] = market_bonus
    current_w["leagues"] = leagues_dict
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
                        eid = item.get("event_id")
                        if eid and eid not in archive:
                            archive[eid] = item
            except:
                pass

    for pred in new_predictions:
        eid = pred.get("event_id")
        if eid and archive.get(eid, {}).get("status") != "finished":
            archive[eid] = pred

    api_host = ".".join(["site", "api", "espn", "com"])
    leagues_to_check = [
        ("soccer", "ita.1"), ("soccer", "ita.2"), ("soccer", "eng.1"), ("soccer", "eng.2"),
        ("soccer", "ger.1"), ("soccer", "ger.2"), ("soccer", "esp.1"), ("soccer", "esp.2"),
        ("soccer", "fra.1"), ("soccer", "fra.2"), ("soccer", "ned.1"),
        ("basketball", "nba"), ("basketball", "wnba")
    ]
    completed_scores = dict()
    for sport_slug, league_slug in leagues_to_check:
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
                        completed_scores[str(ev["id"])] = (int(h_c["score"]), int(a_c["score"]))
            except:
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
            p = rec["probs"]
            pred_sign = max(p, key=p.get)
            rec["hit_1x2"] = bool(actual_sign == pred_sign)
            rec["pred_sign"] = pred_sign
            if rec["sport"] == "Calcio":
                rec["hit_over"] = bool(("Over 2.5" in rec.get("over25", "")) == ((hg + ag) > 2.5))
                rec["hit_btts"] = bool(("(Gol)" in rec.get("btts", "")) == (hg > 0 and ag > 0))
            else:
                rec["hit_over"] = None
                rec["hit_btts"] = None
        if rec.get("status") == "finished":
            verified_list.append(rec)

    verified_list.sort(key=lambda x: x.get("sort_key", ""), reverse=True)
    verified_list = verified_list[:250]
    updated_w = recalibrate_ai_weights(verified_list, ai_w)
    with open("data/ai_weights.json", "w", encoding="utf-8") as f:
        json.dump(updated_w, f, indent=4, default=bool)

    tot_1x2 = len(verified_list)
    win_1x2 = sum(1 for r in verified_list if r.get("hit_1x2"))
    soccer_list = [r for r in verified_list if r.get("sport") == "Calcio"]
    win_over = sum(1 for r in soccer_list if r.get("hit_over"))
    win_btts = sum(1 for r in soccer_list if r.get("hit_btts"))

    cutoff_7d = (now_dt - timedelta(days=7)).strftime("%Y-%m-%d")
    recent_7d = [r for r in verified_list if r.get("sort_key", "") >= cutoff_7d]
    win_7d = sum(1 for r in recent_7d if r.get("hit_1x2"))
    acc_7d = round((win_7d / len(recent_7d)) * 100) if len(recent_7d) > 0 else 0

    stats = {
        "total": tot_1x2,
        "acc_1x2": round((win_1x2 / tot_1x2) * 100) if tot_1x2 > 0 else 0,
        "acc_over": round((win_over / len(soccer_list)) * 100) if len(soccer_list) > 0 else 0,
        "acc_btts": round((win_btts / len(soccer_list)) * 100) if len(soccer_list) > 0 else 0,
        "recent_7d_total": len(recent_7d),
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


def main():
    now = datetime.now()
    ai_w = load_ai_weights()
    all_predictions = get_football_predictions(now, ai_w) + get_basketball_predictions(now, ai_w)
    all_predictions.sort(key=lambda x: x["sort_key"])

    os.makedirs("data", exist_ok=True)
    update_and_verify_history(now, all_predictions, ai_w)
    update_standings_file()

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

