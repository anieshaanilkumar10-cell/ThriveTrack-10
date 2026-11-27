# ThriveTrack — Student Wellness Recommendation System

A Streamlit mini-project prototype based on the Team 4 synopsis for BAD24507.

## Features
- Daily self-check-in: mood, stress, sleep, physical activity, study hours and water intake
- Personalized rule-based wellness recommendations
- Wellness indicator (0–100) for project visualization; not a medical score
- Progress charts and downloadable CSV report
- Daily habit tracker
- Check-in streak
- Student profile
- SQLite persistence

## Requirements
- Python 3.10 or newer
- VS Code
- Internet connection for first-time package installation

## Run in VS Code

1. Extract the ZIP file.
2. Open the `ThriveTrack` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:

   Windows:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

   macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

5. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

6. Start the app:
   ```bash
   streamlit run app.py
   ```

7. Streamlit will open the app in your browser, usually at `http://localhost:8501`.

## Project files
- `app.py` — Streamlit application
- `requirements.txt` — Python packages
- `thrivetrack.db` — created automatically when the app first runs; stores local check-ins, habits and profile

## Important project note
The current recommendation engine is a transparent rule-based prototype. It uses the student's latest self-reported values to produce suggestions. It is not a clinical tool and does not diagnose or treat any condition. If your project rubric specifically requires a generative-AI API, that can be added as a separate integration using a protected API key and with a rule-based fallback.

## Deploying
For a public demo, push the source files to a GitHub repository and deploy using Streamlit Community Cloud. Do not upload private student data, the SQLite database, or API keys to GitHub.
