# Sports Match Predictor

A Flask web app that predicts the winning probability between two sports teams using Google Gemini, combined with real match/head-to-head data and live weather conditions at the venue.

## Features
- Supports multiple sports (football, basketball, and others via a fallback data source)
- Pulls real head-to-head history or recent form for the two teams
- Pulls live weather at the match venue
- Uses Gemini to generate a probability estimate and short reasoning, grounded in that real data

## Project Structure
```
├── hars.py              # Main Flask app
├── template/
│   └── idk.html         # Frontend page
├── requirements.txt      # Python dependencies
└── .env                  # API keys (not included in repo — you create this yourself)
```

## Setup

### 1. Clone the repository
```
git clone https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git
cd YOUR-REPO-NAME
```

### 2. Create a virtual environment (optional but recommended)
```
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies
```
pip install -r requirements.txt
```

### 4. Create a `.env` file
In the project root, create a file named `.env` with:
```
GEMINI_API_KEY=your_gemini_key_here
OPENWEATHER_API_KEY=your_openweathermap_key_here
RAPIDAPI_KEY=your_rapidapi_key_here
```

Get your keys here:
- Gemini: https://aistudio.google.com/apikey
- OpenWeatherMap: https://openweathermap.org/api
- RapidAPI (API-Football / API-Basketball): https://rapidapi.com

### 5. Run the app
```
python hars.py
```
Then open `http://127.0.0.1:5000` in your browser.

## API Usage
Send a POST request to `/predict` with JSON like:
```json
{
  "sport": "football",
  "t1": "Arsenal",
  "t2": "Chelsea",
  "venue": "London"
}
```

## Notes
- Real head-to-head data is available for football and basketball via API-Sports (RapidAPI). Other sports fall back to recent form data from TheSportsDB.
- Never commit your `.env` file — it contains private API keys.
