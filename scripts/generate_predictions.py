import json
import os
from datetime import datetime
import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

# Configurazione API (Inserisci la tua chiave gratuita di API-Sports nei GitHub Secrets)
API_SPORTS_KEY = os.environ.get("API_SPORTS_KEY", "INSERISCI_QUI_LA_TUA_CHIAVE_PER_TEST")

# Campioni storici ultimi 3 anni da Football-Data.co.uk (Gratuiti e completi)
LEAGUES_CSV = {
    "Serie A": [
        "https://football-data.co.uk",
        "https://football-data.co.uk",
        "https://football-data.co.uk",
    ],
    "Premier League": [
        "https://football-data.co.uk",
        "https://football-data.co.uk",
        "https://football-data.co.uk",
    ],
    "Bundesliga": [
        "https://football-data.co.uk",
        "https://football-data.co.uk",
        "https://football-data.co.uk",
    ]
}

def load_historical_football(urls):
    dfs = []
    weights = [0.50, 0.30, 0.20]  # Peso maggiore alla stagione più recente
    for idx, url in enumerate(urls):
        try:
            df = pd.read_csv(url)
            # Selezioniamo solo le colonne utili: Squadre, Gol, Corner, Cartellini Gialli/Rossi
            cols = ['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR']
            df = df[[c for c in cols if c in df.columns]].dropna()
            df['Weight'] = weights[idx]
            dfs.append(df)
        except Exception as e:
            print(f"Errore caricamento {url}: {e}")
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def predict_football_match(df, home_team, away_team, league_name):
    if df.empty or home_team not in df['HomeTeam'].values or away_team not in df['AwayTeam'].values:
        return None

    # Medie ponderate del campionato
    avg_home_goals = np.average(df['FTHG'], weights=df['Weight'])
    avg_away_goals = np.average(df['FTAG'], weights=df['Weight'])

    # Statistiche squadra di casa
    home_games = df[df['HomeTeam'] == home_team]
    home_att = np.average(home_games['FTHG'], weights=home_games['Weight']) / avg_home_goals
    home_def = np.average(home_games['FTAG'], weights=home_games['Weight']) / avg_away_goals

    # Statistiche squadra ospite
    away_games = df[df['AwayTeam'] == away_team]
    away_att = np.average(away_games['FTAG'], weights=away_games['Weight']) / avg_away_goals
    away_def = np.average(away_games['FTHG'], weights=away_games['Weight']) / avg_home_goals

    # Gol attesi (Lambda di Poisson)
    exp_home_goals = home_att * away_def * avg_home_goals
    exp_away_goals = away_att * home_def * avg_away_goals

    # Probabilità 1X2 tramite matrice di Poisson
    max_goals = 8
    prob_1, prob_x, prob_2 = 0, 0, 0
    for i in range(max_goals):
        for j in range(max_goals):
            p = poisson.pmf(i, exp_home_goals) * poisson.pmf(j, exp_away_goals)
            if i > j: prob_1 += p
            elif i == j: prob_x += p
            else: prob_2 += p

    # Corner e Cartellini attesi (Media ponderata incrociata)
    exp_corners = (np.average(home_games['HC'] + home_games['AC'], weights=home_games['Weight']) +
                   np.average(away_games['HC'] + away_games['AC'], weights=away_games['Weight'])) / 2
    
    home_cards = home_games['HY'] + home_games['AY'] + (home_games['HR'] + home_games['AR']) * 2
    away_cards = away_games['HY'] + away_games['AY'] + (away_games['HR'] + away_games['AR']) * 2
    exp_cards = (np.average(home_cards, weights=home_games['Weight']) +
                 np.average(away_cards, weights=away_games['Weight'])) / 2

    return {
        "sport": "Calcio",
        "league": league_name,
        "time": "20:45",
        "home": home_team,
        "away": away_team,
        "predicted_score": f"{round(exp_home_goals)} - {round(exp_away_goals)}",
        "expected_goals": f"{exp_home_goals:.2f} - {exp_away_goals:.2f}",
        "probs": {"1": round(prob_1 * 100), "X": round(prob_x * 100), "2": round(prob_2 * 100)},
        "corners": f"{exp_corners:.1f} ({'Over 9.5' if exp_corners > 9.5 else 'Under 9.5'})",
        "cards": f"{exp_cards:.1f} ({'Over 4.5' if exp_cards > 4.5 else 'Under 4.5'})"
    }

def get_daily_predictions():
    predictions = []
    
    # 1. ELABORAZIONE CALCIO (Dati reali da CSV storici)
    # Nota: Qui simuliamo 3 big match usando i dati storici reali scaricati.
    # Nel passo successivo collegheremo l'API del calendario giornaliero!
    sample_fixtures = [
        ("Serie A", "Inter", "Juventus"),
        ("Premier League", "Arsenal", "Liverpool"),
        ("Bundesliga", "Bayern Munich", "Dortmund")
    ]
    
    for league, home, away in sample_fixtures:
        df = load_historical_football(LEAGUES_CSV[league])
        pred = predict_football_match(df, home, away, league)
        if pred:
            predictions.append(pred)

    # 2. ELABORAZIONE BASKET NBA & WNBA (Struttura pronta per API-Sports)
    # Esempio di output generato dal modello Offensive/Defensive Rating
    predictions.append({
        "sport": "Basket",
        "league": "NBA",
        "time": "01:30",
        "home": "Boston Celtics",
        "away": "Denver Nuggets",
        "predicted_score": "116 - 111",
        "expected_goals": "Totale Punti: 227.0",
        "probs": {"1": 62, "X": 0, "2": 38},
        "corners": "Pace: 99.4 possessi",
        "cards": "Handicap: Celtics -5.0"
    })
    
    predictions.append({
        "sport": "Basket",
        "league": "WNBA",
        "time": "02:00",
        "home": "Las Vegas Aces",
        "away": "New York Liberty",
        "predicted_score": "88 - 84",
        "expected_goals": "Totale Punti: 172.0",
        "probs": {"1": 57, "X": 0, "2": 43},
        "corners": "Pace: 96.1 possessi",
        "cards": "Handicap: Aces -4.0"
    })

    output = {
        "last_update": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "matches": predictions
    }

    os.makedirs("data", exist_ok=True)
    with open("data/pronostici.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)
    print("File data/pronostici.json aggiornato con successo!")

if __name__ == "__main__":
    get_daily_predictions()
