def apply_recent_form_boost(games_df):
    w = games_df['Weight'].copy().values
    # Diamo peso extra (0.75) alle ultime 5 partite della stagione corrente
    current_mask = (games_df['SeasonIdx'] == 0).values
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
                league_count += 1
        print(f"Calcio {info['name']}: elaborate {league_count} partite")
    return results
def load_3yr_basketball_stats(api_host, slug, default_pts):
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
        ppgs = [r[0] for r in records]
        oppgs = [r[1] for r in records]
        ws = [r[2] for r in records]
        weighted_stats[t_name] = {
            "ppg": np.average(ppgs, weights=ws),
            "oppg": np.average(oppgs, weights=ws)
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
        team_stats = load_3yr_basketball_stats(api_host, slug, default_pts)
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

                h_st = team_stats.get(home_name, {"ppg": default_pts, "oppg": default_pts})
                a_st = team_stats.get(away_name, {"ppg": default_pts, "oppg": default_pts})

                exp_home = (h_st["ppg"] + a_st["oppg"]) / 2 + 1.5
                exp_away = (a_st["ppg"] + h_st["oppg"]) / 2 - 1.5
                diff = exp_home - exp_away
                tot_pts = exp_home + exp_away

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
                    "expected_goals": f"Totale Punti: {tot_pts:.1f}",
                    "probs": {"1": prob_1, "X": 0, "2": prob_2},
                    "over25": f"Linea O/U: {tot_pts:.1f}",
                    "btts": f"Scarto: {abs(diff):.1f} pt",
                    "corners": f"Offesa: {h_st['ppg']:.1f} / {a_st['ppg']:.1f}",
                    "cards": f"Handicap: {home_c['team']['abbreviation']} {-diff:+.1f}"
                })
                league_count += 1
        print(f"Basket {league_name}: elaborate {league_count} partite")
    return results

def main():
    now = datetime.now()
    print(f"Avvio calcolo pronostici avanzati dal {now.strftime('%d/%m/%Y')}...")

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
    print(f"Completato! Salvate {len(all_predictions)} partite.")

if __name__ == "__main__":
    main()
        function renderMatches(matches) {
            const grid = document.getElementById('matches-grid');
            if (matches.length === 0) {
                grid.innerHTML = `
                    <div class="col-span-full text-center py-14 text-slate-400 match-box p-8">
                        <p class="text-sm font-bold text-slate-200">Nessuna partita trovata</p>
                        <p class="text-xs mt-1.5 text-slate-400">Prova a cambiare campionato o data.</p>
                    </div>`;
                return;
            }

            grid.innerHTML = matches.map(m => {
                const isBasket = m.sport === 'Basket';
                const top = isTopPick(m);
                const sportIcon = isBasket ? '🏀' : '⚽';

                return `
                <article class="match-box ${top ? 'top-pick-box' : ''} p-6 flex flex-col justify-between space-y-5">
                    
                    <div class="flex justify-between items-center text-xs">
                        <span class="font-bold text-slate-400">
                            ${sportIcon} ${m.league} ${top ? '• <span class="text-amber-400">🔥 TOP</span>' : ''}
                        </span>
                        <span class="font-semibold text-slate-400">
                            ${m.time}
                        </span>
                    </div>

                    <div class="flex items-center justify-between gap-3 py-1">
                        <div class="w-[37%] font-extrabold text-base text-white leading-snug">
                            ${m.home}
                        </div>
                        <div class="w-[26%] text-center">
                            <span class="font-black text-2xl text-emerald-400 tracking-tight">
                                ${m.predicted_score}
                            </span>
                        </div>
                        <div class="w-[37%] font-extrabold text-base text-white text-right leading-snug">
                            ${m.away}
                        </div>
                    </div>

                    <div class="text-center text-xs text-slate-400 font-medium">
                        ${m.expected_goals}
                    </div>

                    <div class="flex justify-between items-center text-xs font-bold pt-1">
                        <span class="text-slate-200">1: <span class="text-emerald-400">${m.probs['1']}%</span></span>
                        ${!isBasket ? `<span class="text-slate-200">X: <span class="text-slate-400">${m.probs['X']}%</span></span>` : ''}
                        <span class="text-slate-200">2: <span class="text-sky-400">${m.probs['2']}%</span></span>
                    </div>

                    <div class="grid grid-cols-2 gap-y-4 gap-x-3 text-xs text-slate-300 pt-1">
                        <div>
                            <span class="text-slate-500 block text-[11px] mb-0.5">${isBasket ? 'Totale Atteso' : 'Gol Over/Under'}</span>
                            <span class="font-bold">${m.over25 || '-'}</span>
                        </div>
                        <div class="text-right">
                            <span class="text-slate-500 block text-[11px] mb-0.5">${isBasket ? 'Differenza Punti' : 'Gol / NoGol'}</span>
                            <span class="font-bold">${m.btts || '-'}</span>
                        </div>
                        <div>
                            <span class="text-slate-500 block text-[11px] mb-0.5">${isBasket ? 'Medie Punti' : 'Corner Attesi'}</span>
                            <span class="font-bold">${m.corners}</span>
                        </div>
                        <div class="text-right">
                            <span class="text-slate-500 block text-[11px] mb-0.5">${isBasket ? 'Linea Spread' : 'Cartellini'}</span>
                            <span class="font-bold">${m.cards}</span>
                        </div>
                    </div>

                </article>`;
            }).join('');
        }

        loadData();
    </script>
</body>
</html>
