import os
import json
import requests
from flask import Flask, request, jsonify, render_template
import google.generativeai as genai
from dotenv import load_dotenv

# -----------------------
# LOAD KEYS FROM .env FILE (never hardcode keys in the script!)
# -----------------------
load_dotenv()

GEMINI_API_KEY = os.environ.get(" AIszaSyDg5320OsVnr3431bfNrSjARJI6hqub9I")
OPENWEATHER_API_KEY = os.environ.get("e6719550c2f6bb99ec9e031a16fe0732")
RAPIDAPI_KEY = os.environ.get("61fe39a9dbmshe663bc1fe248163p1374bcjsn63ba2aa5de3")

genai.configure(api_key=GEMINI_API_KEY)
smodel = genai.GenerativeModel("gemini-1.5-flash")

app = Flask(__name__, template_folder="template")

# -----------------------
# API-SPORTS (RapidAPI) HOSTS PER SPORT
# Same RAPIDAPI_KEY works across all of these once you subscribe to each
# sport's free plan on RapidAPI (api-football, api-basketball, etc.)
# -----------------------
SPORT_HOSTS = {
    "football": "api-football-v1.p.rapidapi.com",
    "soccer": "api-football-v1.p.rapidapi.com",
    "basketball": "api-basketball.p.rapidapi.com",
}

# TheSportsDB free key, used as a fallback for sports not covered above
SPORTSDB_KEY = "3"
SPORTSDB_BASE = f"https://www.thesportsdb.com/api/v1/json/{SPORTSDB_KEY}"


# -----------------------
# WEATHER
# -----------------------

def get_weather(city):
    """Fetch current weather for the match venue city."""
    if not city or not OPENWEATHER_API_KEY:
        return "Weather data not available"

    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"}
        res = requests.get(url, params=params, timeout=5)
        data = res.json()

        if res.status_code != 200:
            return "Weather data not available"

        condition = data["weather"][0]["description"]
        temp = data["main"]["temp"]
        wind = data["wind"]["speed"]
        return f"{condition}, {temp}°C, wind {wind} m/s"
    except Exception:
        return "Weather data not available"


# -----------------------
# API-SPORTS (RapidAPI) HELPERS — used for football & basketball
# -----------------------

def get_team_id(team_name, host):
    """Look up a team's ID on API-Sports by name."""
    try:
        url = f"https://{host}/teams"
        headers = {"x-rapidapi-host": host, "x-rapidapi-key": RAPIDAPI_KEY}
        res = requests.get(url, headers=headers, params={"search": team_name}, timeout=5)
        data = res.json()
        results = data.get("response")
        if not results:
            return None
        return results[0]["team"]["id"]
    except Exception:
        return None


def get_head_to_head(team1, team2, host):
    """Fetch real head-to-head fixture history between two teams via API-Sports."""
    id1 = get_team_id(team1, host)
    id2 = get_team_id(team2, host)

    if not id1 or not id2:
        return f"Could not find team IDs for {team1} / {team2}"

    try:
        endpoint = "fixtures/headtohead" if "football" in host else "games/headtohead"
        url = f"https://{host}/{endpoint}"
        headers = {"x-rapidapi-host": host, "x-rapidapi-key": RAPIDAPI_KEY}
        res = requests.get(url, headers=headers, params={"h2h": f"{id1}-{id2}"}, timeout=5)
        data = res.json()

        matches = data.get("response")
        if not matches:
            return f"No head-to-head history found between {team1} and {team2}"

        summary = []
        for m in matches[:5]:
            teams = m.get("teams", {})
            goals = m.get("goals", {})
            home = teams.get("home", {}).get("name", "?")
            away = teams.get("away", {}).get("name", "?")
            hg = goals.get("home")
            ag = goals.get("away")
            summary.append(f"{home} {hg}-{ag} {away}")

        return "; ".join(summary)
    except Exception:
        return f"Could not fetch head-to-head data for {team1} vs {team2}"


# -----------------------
# THESPORTSDB FALLBACK — used for sports not in SPORT_HOSTS (e.g. cricket)
# -----------------------

def get_team_recent_form(team_name):
    """Fetch a team's last 5 results from TheSportsDB (free, no key needed)."""
    try:
        search_url = f"{SPORTSDB_BASE}/searchteams.php"
        res = requests.get(search_url, params={"t": team_name}, timeout=5)
        data = res.json()

        teams = data.get("teams")
        if not teams:
            return f"No recent form data found for {team_name}"

        team_id = teams[0]["idTeam"]

        form_url = f"{SPORTSDB_BASE}/eventslast.php"
        res = requests.get(form_url, params={"id": team_id}, timeout=5)
        events_data = res.json()

        results = events_data.get("results")
        if not results:
            return f"No recent match history found for {team_name}"

        summary = []
        for ev in results[:5]:
            home = ev.get("strHomeTeam")
            away = ev.get("strAwayTeam")
            hs = ev.get("intHomeScore")
            as_ = ev.get("intAwayScore")
            summary.append(f"{home} {hs}-{as_} {away}")

        return "; ".join(summary)
    except Exception:
        return f"Could not fetch recent form for {team_name}"


def get_match_data(sport, team1, team2):
    """Route to API-Sports (real head-to-head) if the sport is supported, else fall back."""
    host = SPORT_HOSTS.get(sport.lower())
    if host and RAPIDAPI_KEY:
        return get_head_to_head(team1, team2, host)
    else:
        form1 = get_team_recent_form(team1)
        form2 = get_team_recent_form(team2)
        return f"{team1} recent form: {form1} | {team2} recent form: {form2}"


# -----------------------
# ROUTES
# -----------------------

@app.route("/")
def home():
    return render_template("idk.html")


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json()

    sport = data.get("sport")
    team1 = data.get("t1")
    team2 = data.get("t2")
    venue_city = data.get("venue")  # optional: city where the match is being played

    match_data = get_match_data(sport, team1, team2)
    weather = get_weather(venue_city) if venue_city else "Not provided"

    prompt = f"""
    You are predicting the outcome of a {sport} match between {team1} and {team2}.

    Match history / recent form data: {match_data}
    Weather conditions at venue: {weather}

    Using this real data, estimate the winning probability for each team.
    Consider head-to-head or recent form, and how weather conditions typically
    affect this sport (e.g. rain/wind affecting outdoor sports, heat affecting stamina).

    Return ONLY valid JSON in this exact format, with no markdown formatting:
    {{
        "p1": number,
        "p2": number,
        "reasoning": "short explanation referencing the match data and weather"
    }}
    """

    try:
        response = smodel.generate_content(prompt)

        clean_text = response.text.replace("```json", "").replace("```", "").strip()
        result = json.loads(clean_text)

        result["match_data"] = match_data
        result["weather"] = weather

        return jsonify(result)

    except Exception as e:
        return jsonify({
            "p1": 50,
            "p2": 50,
            "reasoning": f"Error: {str(e)}"
        })


if __name__ == "__main__":
    app.run(debug=True)
