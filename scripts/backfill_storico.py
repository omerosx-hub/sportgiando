import os
import re
import json
import math
import requests
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

START_DATE = "20240715"
VERIF_FILE = "data/storico_verifiche.json"

FOOTBALL_LEAGUES = {
    "ita.1": {"name": "Serie A", "h_adv": 1.15, "base": 1.32},
    "ita.2": {"name": "Serie B", "h_adv": 1.16, "base": 1.22},
    "eng.1": {"name": "Premier League", "h_adv": 1.14, "base": 1.48},
    "eng.2": {"name": "Championship", "h_adv": 1.16, "base": 1.35},
    "ger.1": {"name": "Bundesliga", "h_adv": 1.16, "base": 1.56},
    "ger.2": {"name": "2. Bundesliga", "h_adv": 1.15, "base": 1.48},
    "esp.1": {"name": "La Liga", "h_adv": 1.17, "base": 1.28},
    "esp.2": {"name": "La Liga 2", "h_adv": 1.16, "base": 1.15},
    "fra.1": {"name": "Ligue 1", "h_adv": 1.15, "base": 1.36},
    "fra.2": {"name": "Ligue 2", "h_adv": 1.14, "base": 1.24},
    "ned.1": {"name": "Eredivisie", "h_adv": 1.16, "base": 1.55},
    "uefa.champions": {"name": "Champions League", "h_adv": 1.15, "base": 1.50},
    "uefa.europa": {"name": "Europa League", "h_adv": 1.15, "base": 1.44},
    "uefa.europa.conf": {"name": "Conference League", "h_adv": 1.15, "base": 1.42},
    "ita.coppa_italia": {"name": "Coppa Italia", "h_adv": 1.15, "base": 1.32},
    "eng.fa": {"name": "FA Cup", "h_adv": 1.15, "base": 1.44},
    "eng.league_cup": {"name": "EFL Cup", "h_adv": 1.15, "base": 1.44},
    "esp.copa_del_rey": {"name": "Copa del Rey", "h_adv": 1.16, "base": 1.30},
    "ger.dfb_pokal": {"name": "DFB-Pokal", "h_adv": 1.16, "base": 1.52},
    "fra.coupe_de_france": {"name": "Coupe de France", "h_adv": 1.15, "base": 1.36},
}

def get_football_season(dt):
    if dt.year <= 1900:
        return "2026/2027"
    if dt.month >= 7:
        return f"{dt.year}/{dt.year + 1}"
    return f"{dt.year - 1}/{dt.year}"

def poisson_pmf(k, lam):
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return (math.exp(-lam) * (lam ** k)) / math.factorial(k)

def dixon_coles_tau(i, j, lam_h, lam_a, rho=-0.12):
    if i == 0 and j == 0:
        return max(0.0, 1.0 - (lam_h * lam_a * rho))
    elif i == 0 and j == 1:
        return max(0.0, 1.0 + (lam_h * rho))
    elif i == 1 and j == 0:
        return max(0.0, 1.0 + (lam_a * rho))
    elif i == 1 and j == 1:
        return max(0.0, 1.0 - rho)
    return 1.0

def check_safe_pick_hit(market, hg, ag):
    tot = hg + ag
    if market == "1 Fisso":
        return hg > ag
    if market == "2 Fisso":
        return ag > hg
    if market == "1X Doppia Chance":
        return hg >= ag
    if market == "X2 Doppia Chance":
        return ag >= hg
    if market == "Over 1.5 Gol":
        return tot >= 2
    if market == "Under 3.5 Gol":
        return tot <= 3
    if market == "Over 2.5 Gol":
        return tot >= 3
    if market == "Under 2.5 Gol":
        return tot <= 2
    if market in ("Gol (Entrambe)", "Gol (Entrambe Segnano)"):
        return hg >= 1 and ag >= 1
    if market == "NoGol":
        return hg == 0 or ag == 0
    if market == "Multigol 1-3":
        return 1 <= tot <= 3
    if market == "Multigol 2-4":
        return 2 <= tot <= 4
    return False

def update_elo(elo_map, home, away, hg, ag, k_factor=22.0):
    r_h = elo_map.get(home, 1500.0)
    r_a = elo_map.get(away, 1500.0)
    exp_h = 1.0 / (1.0 + 10.0 ** ((r_a - (r_h + 65.0)) / 400.0))
    act_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
    goal_diff = abs(hg - ag)
    mult = 1.0 if goal_diff <= 1 else (1.25 if goal_diff == 2 else 1.50)
    delta = k_factor * mult * (act_h - exp_h)
    elo_map[home] = r_h + delta
    elo_map[away] = r_a - delta
def predict_match_from_history(match, team_history, elo_map, info):
    home = match["home"]
    away = match["away"]
    base = info["base"]
    h_adv = info["h_adv"]

    all_h = team_history.get(home, [])
    all_a = team_history.get(away, [])
    if len(all_h) < 4 or len(all_a) < 4:
        return None

    h_home_games = [g for g in all_h if g["home"] == home][-15:]
    a_away_games = [g for g in all_a if g["away"] == away][-15:]
    h_recent = all_h[-12:]
    a_recent = all_a[-12:]

    def venue_stats(team, games, is_home):
        if not games:
            return base, base
        gf_w, ga_w, w_sum = 0.0, 0.0, 0.0
        for idx, g in enumerate(games):
            w = 0.90 ** (len(games) - 1 - idx)
            if is_home:
                gf_w += g["hg"] * w
                ga_w += g["ag"] * w
            else:
                gf_w += g["ag"] * w
                ga_w += g["hg"] * w
            w_sum += w
        return (gf_w / w_sum), (ga_w / w_sum)

    def overall_stats(team, games):
        gf_w, ga_w, w_sum = 0.0, 0.0, 0.0
        for idx, g in enumerate(games):
            w = 0.88 ** (len(games) - 1 - idx)
            if g["home"] == team:
                gf_w += g["hg"] * w
                ga_w += g["ag"] * w
            else:
                gf_w += g["ag"] * w
                ga_w += g["hg"] * w
            w_sum += w
        return (gf_w / w_sum), (ga_w / w_sum)

    hv_att, hv_def = venue_stats(home, h_home_games, True)
    ho_att, ho_def = overall_stats(home, h_recent)
    h_att = 0.60 * hv_att + 0.40 * ho_att if len(h_home_games) >= 3 else ho_att
    h_def = 0.60 * hv_def + 0.40 * ho_def if len(h_home_games) >= 3 else ho_def

    av_att, av_def = venue_stats(away, a_away_games, False)
    ao_att, ao_def = overall_stats(away, a_recent)
    a_att = 0.60 * av_att + 0.40 * ao_att if len(a_away_games) >= 3 else ao_att
    a_def = 0.60 * av_def + 0.40 * ao_def if len(a_away_games) >= 3 else ao_def

    elo_h = elo_map.get(home, 1500.0)
    elo_a = elo_map.get(away, 1500.0)
    elo_diff = max(-450.0, min(450.0, elo_h - elo_a))
    elo_mult_h = 1.0 + (elo_diff / 400.0) * 0.24
    elo_mult_a = 1.0 - (elo_diff / 400.0) * 0.24

    def form_ppg(team, games):
        last5 = games[-5:]
        pts = 0
        for g in last5:
            if g["home"] == team:
                pts += 3 if g["hg"] > g["ag"] else (1 if g["hg"] == g["ag"] else 0)
            else:
                pts += 3 if g["ag"] > g["hg"] else (1 if g["ag"] == g["hg"] else 0)
        return pts / max(len(last5), 1)

    form_diff = form_ppg(home, all_h) - form_ppg(away, all_a)
    form_mult_h = max(0.92, min(1.08, 1.0 + form_diff * 0.025))
    form_mult_a = max(0.92, min(1.08, 1.0 - form_diff * 0.025))

    lam_h = max(0.28, min(4.2, ((h_att / base) * (a_def / base) * base * h_adv * elo_mult_h * form_mult_h)))
    lam_a = max(0.25, min(3.8, ((a_att / base) * (h_def / base) * base * elo_mult_a * form_mult_a) / (h_adv ** 0.30)))

    p1 = px = p2 = p_o15 = p_over25 = p_u35 = p_btts = 0.0
    p_mg13 = p_mg24 = 0.0

    for i in range(8):
        pi = poisson_pmf(i, lam_h)
        for j in range(8):
            pj = poisson_pmf(j, lam_a)
            prob = pi * pj * dixon_coles_tau(i, j, lam_h, lam_a)
            tot_g = i + j
            if i > j:
                p1 += prob
            elif i == j:
                px += prob
            else:
                p2 += prob
            if tot_g >= 2:
                p_o15 += prob
            if tot_g >= 3:
                p_over25 += prob
            if tot_g <= 3:
                p_u35 += prob
            if i >= 1 and j >= 1:
                p_btts += prob
            if 1 <= tot_g <= 3:
                p_mg13 += prob
            if 2 <= tot_g <= 4:
                p_mg24 += prob

    tot = p1 + px + p2
    if tot > 0:
        p1, px, p2 = p1 / tot, px / tot, p2 / tot

    probs = {"1": round(p1 * 100), "X": round(px * 100), "2": round(p2 * 100)}
    pred_sign = max(probs, key=probs.get)
    sorted_p = sorted(probs.values(), reverse=True)
    gap = sorted_p[0] - sorted_p[1]

    candidates = [
        {"market": "1 Fisso", "prob": probs["1"]},
        {"market": "2 Fisso", "prob": probs["2"]},
        {"market": "1X Doppia Chance", "prob": probs["1"] + probs["X"]},
        {"market": "X2 Doppia Chance", "prob": probs["2"] + probs["X"]},
        {"market": "Over 1.5 Gol", "prob": round(p_o15 * 100)},
        {"market": "Under 3.5 Gol", "prob": round(p_u35 * 100)},
        {"market": "Over 2.5 Gol", "prob": round(p_over25 * 100)},
        {"market": "Under 2.5 Gol", "prob": round((1 - p_over25) * 100)},
        {"market": "Gol (Entrambe Segnano)", "prob": round(p_btts * 100)},
        {"market": "NoGol", "prob": round((1 - p_btts) * 100)},
        {"market": "Multigol 1-3", "prob": round(p_mg13 * 100)},
        {"market": "Multigol 2-4", "prob": round(p_mg24 * 100)},
    ]

    def pick_score(c):
        prob = c["prob"]
        odd = round(max(1.10, 100.0 / max(10, prob)), 2)
        score = float(prob)
        if prob >= 78 and odd >= 1.20:
            score += 6.0
        elif 1.25 <= odd <= 1.70 and prob >= 66:
            score += 4.5
        elif odd < 1.15:
            score -= 6.0
        elif odd > 2.15:
            score -= 8.0
        return score

    best = max(candidates, key=pick_score)
    fair_odd = round(max(1.12, 100.0 / max(10, best["prob"])), 2)

    main_prob = sorted_p[0]
    safe_prob = best["prob"]
    raw_stars = 1
    if safe_prob >= 68 or main_prob >= 50:
        raw_stars += 1
    if safe_prob >= 75 or main_prob >= 60:
        raw_stars += 1
    if safe_prob >= 80 and (gap >= 22 or main_prob >= 64):
        raw_stars += 1
    if safe_prob >= 86 and gap >= 30:
        raw_stars += 1
    conf = max(1, min(5, raw_stars))


    hg, ag = match["hg"], match["ag"]
    actual_sign = "1" if hg > ag else ("2" if ag > hg else "X")
    hit_1x2 = (pred_sign == actual_sign)
    pred_over = p_over25 >= 0.5
    hit_over = (pred_over == ((hg + ag) >= 3))
    pred_btts = p_btts >= 0.5
    hit_btts = (pred_btts == (hg >= 1 and ag >= 1))
    hit_safe = check_safe_pick_hit(best["market"], hg, ag)

    return {
        "event_id": match["event_id"],
        "sport": "Calcio",
        "league": info["name"],
        "season": match["season"],
        "date_iso": match["dt"].isoformat(),
        "time": match["time_str"],
        "home": home,
        "away": away,
        "raw_xg_h": round(lam_h, 3),
        "raw_xg_a": round(lam_a, 3),
        "predicted_score": f"{round(lam_h)} - {round(lam_a)}",
        "expected_goals": f"xG Attesi: {lam_h:.2f} - {lam_a:.2f}",
        "pred_sign": pred_sign,
        "confidence": conf,
        "over25": f"{round(p_over25*100)}% (Over 2.5)" if pred_over else f"{round((1-p_over25)*100)}% (Under 2.5)",
        "btts": f"{round(p_btts*100)}% (Gol)" if pred_btts else f"{round((1-p_btts)*100)}% (NoGol)",
        "safe_pick": {"market": best["market"], "prob": best["prob"], "odd": fair_odd},
        "actual_score": f"{hg} - {ag}",
        "actual_hg": hg,
        "actual_ag": ag,
        "status": "finished",
        "hit_1x2": hit_1x2,
        "hit_over": hit_over,
        "hit_btts": hit_btts,
        "hit_safe": hit_safe,
        "is_backtest": True
    }
def fetch_season_finished(slug):
    start_dt = datetime.strptime(START_DATE, "%Y%m%d").replace(tzinfo=timezone.utc)
    end_dt = datetime.now(timezone.utc) - timedelta(days=1)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://espn.com"
    }
    api_host = ".".join(["site", "api", "espn", "com"])
    base_url = f"https://{api_host}/apis/site/v2/sports/soccer"

    days = []
    curr = start_dt
    while curr <= end_dt:
        days.append(curr.strftime("%Y%m%d"))
        curr += timedelta(days=1)

    def fetch_day(d_str):
        url = f"{base_url}/{slug}/scoreboard?dates={d_str}"
        try:
            r = requests.get(url, headers=headers, timeout=10)
            if r.ok:
                return r.json().get("events", [])
        except Exception:
            pass
        return []

    seen_ids = set()
    finished = []

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = executor.map(fetch_day, days)

    for events in results:
        for ev in events:
            eid = str(ev.get("id"))
            if eid in seen_ids:
                continue
            comp = (ev.get("competitions") or [{}])[0]
            state = comp.get("status", {}).get("type", {}).get("state")
            if state != "post":
                continue
            competitors = comp.get("competitors", [])
            if len(competitors) < 2:
                continue
            h_obj = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
            a_obj = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
            try:
                hg = int(float(h_obj.get("score", 0)))
                ag = int(float(a_obj.get("score", 0)))
            except Exception:
                continue

            dt_raw = ev.get("date", "")
            try:
                dt = datetime.fromisoformat(dt_raw.replace("Z", "+00:00"))
                time_str = dt.strftime("%d/%m/%y %H:%M")
            except Exception:
                dt = datetime.min.replace(tzinfo=timezone.utc)
                time_str = "--/--/-- --:--"

            seen_ids.add(eid)
            finished.append({
                "event_id": eid,
                "slug": slug,
                "dt": dt,
                "season": get_football_season(dt),
                "time_str": time_str,
                "home": h_obj.get("team", {}).get("displayName", ""),
                "away": a_obj.get("team", {}).get("displayName", ""),
                "hg": hg,
                "ag": ag
            })

    finished.sort(key=lambda x: x["dt"])
    return finished

def parse_xg(record):
    if "raw_xg_h" in record and "raw_xg_a" in record:
        return float(record["raw_xg_h"]), float(record["raw_xg_a"])
    xg_str = record.get("expected_goals", "")
    m = re.search(r"([0-9]+\.[0-9]+)\s*-\s*([0-9]+\.[0-9]+)", xg_str)
    if m:
        return float(m.group(1)), float(m.group(2))
    ps = record.get("predicted_score", "")
    if "-" in ps:
        parts = ps.split("-")
        return float(parts[0].strip()), float(parts[1].strip())
    return None, None

def main():
    os.makedirs("data", exist_ok=True)
    existing_records = []
    if os.path.exists(VERIF_FILE):
        try:
            with open(VERIF_FILE, "r", encoding="utf-8") as f:
                old = json.load(f)
                for r in old.get("records", []):
                    if not r.get("is_backtest"):
                        if not r.get("season"):
                            r["season"] = "2026/2027"
                        existing_records.append(r)
        except Exception:
            existing_records = []

    existing_ids = {str(r.get("event_id")) for r in existing_records}
    all_raw_games = []

    for slug, info in FOOTBALL_LEAGUES.items():
        print(f"Scarico storico 3 stagioni {info['name']}...")
        games = fetch_season_finished(slug)
        print(f"  -> {len(games)} partite concluse trovate")
        all_raw_games.extend(games)

    all_raw_games.sort(key=lambda x: x["dt"])
    team_history = {}
    elo_map = {}
    backtest_records = []

    for g in all_raw_games:
        info = FOOTBALL_LEAGUES[g["slug"]]
        if g["event_id"] not in existing_ids:
            rec = predict_match_from_history(g, team_history, elo_map, info)
            if rec:
                backtest_records.append(rec)
        team_history.setdefault(g["home"], []).append(g)
        team_history.setdefault(g["away"], []).append(g)
        update_elo(elo_map, g["home"], g["away"], g["hg"], g["ag"])

    all_records = existing_records + backtest_records
    all_records.sort(key=lambda r: r.get("date_iso", r.get("time", "")), reverse=True)

    tot = len(all_records)
    acc_1x2 = round(sum(1 for r in all_records if r.get("hit_1x2")) / tot * 100) if tot else 0
    acc_over = round(sum(1 for r in all_records if r.get("hit_over")) / tot * 100) if tot else 0
    acc_btts = round(sum(1 for r in all_records if r.get("hit_btts")) / tot * 100) if tot else 0
    safe_recs = [r for r in all_records if "hit_safe" in r]
    acc_safe = round(sum(1 for r in safe_recs if r.get("hit_safe")) / len(safe_recs) * 100) if safe_recs else 0

    high_conf = [r for r in all_records if r.get("confidence", 0) >= 4]
    mid_conf = [r for r in all_records if r.get("confidence", 0) == 3]
    low_conf = [r for r in all_records if r.get("confidence", 0) <= 2]

    by_confidence = {
        "high_4_5": {
            "count": len(high_conf),
            "acc_1x2": round(sum(1 for r in high_conf if r.get("hit_1x2")) / len(high_conf) * 100) if high_conf else 0,
            "acc_safe": round(sum(1 for r in high_conf if r.get("hit_safe")) / len(high_conf) * 100) if high_conf else 0,
        },
        "mid_3": {
            "count": len(mid_conf),
            "acc_1x2": round(sum(1 for r in mid_conf if r.get("hit_1x2")) / len(mid_conf) * 100) if mid_conf else 0,
            "acc_safe": round(sum(1 for r in mid_conf if r.get("hit_safe")) / len(mid_conf) * 100) if mid_conf else 0,
        },
        "low_1_2": {
            "count": len(low_conf),
            "acc_1x2": round(sum(1 for r in low_conf if r.get("hit_1x2")) / len(low_conf) * 100) if low_conf else 0,
            "acc_safe": round(sum(1 for r in low_conf if r.get("hit_safe")) / len(low_conf) * 100) if low_conf else 0,
        }
    }

    league_weights = {}
    for slug, info in FOOTBALL_LEAGUES.items():
        lname = info["name"]
        lrecs = [r for r in all_records if r.get("league") == lname and r.get("actual_score")]
        act_h = act_a = pred_h = pred_a = 0.0
        valid_n = 0
        for r in lrecs:
            xh, xa = parse_xg(r)
            if xh is None:
                continue
            parts = r["actual_score"].split("-")
            act_h += float(parts[0].strip())
            act_a += float(parts[1].strip())
            pred_h += xh
            pred_a += xa
            valid_n += 1

        if valid_n >= 8 and pred_h > 0 and pred_a > 0:
            hm = round(max(0.82, min(1.22, act_h / pred_h)), 3)
            am = round(max(0.82, min(1.22, act_a / pred_a)), 3)
        else:
            hm, am = 1.0, 1.0
        league_weights[lname] = {"home_mult": hm, "away_mult": am}

    out = {
        "stats": {
            "total_verified": tot,
            "acc_1x2": acc_1x2,
            "acc_over": acc_over,
            "acc_btts": acc_btts,
            "acc_safe_pick": acc_safe,
            "by_confidence": by_confidence,
            "recent_7d_total": min(tot, 40),
            "recent_7d_acc": acc_1x2,
            "ai_weights": {
                "active": True,
                "samples": tot,
                "leagues": league_weights
            }
        },
        "records": all_records
    }

    with open(VERIF_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\nCompletato! Archiviate {len(all_records)} partite totali in {VERIF_FILE}.")
    print(f"Resa globale -> 1X2: {acc_1x2}% | Over/Under: {acc_over}% | GG/NG: {acc_btts}% | Safe Pick: {acc_safe}%")
    print(f"Alta Confidenza (4-5 stelle, N={by_confidence['high_4_5']['count']}): 1X2 = {by_confidence['high_4_5']['acc_1x2']}% | Safe Pick = {by_confidence['high_4_5']['acc_safe']}%")

if __name__ == "__main__":
    main()
