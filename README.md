# Attendance App

A simple Python/Flask attendance tracker with a calm, warm user interface.

## Features

- Add custom subjects
- Mark attendance using tick/cross buttons for present/absent
- View overall and per-subject attendance percentages on the home dashboard
- Enter a weekly timetable and receive simple browser reminders when a class starts
- View past attendance reports per subject

## Setup

1. Create a Python virtual environment:
   ```bash
   python -m venv venv
   ```
2. Activate the environment:
   ```bash
   venv\Scripts\activate.bat  # on Windows powershell use `venv\Scripts\Activate.ps1` if execution policy allows
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   python app.py
   ```

The app will create its SQLite database automatically. To see your dashboard, visit the root URL (e.g. http://127.0.0.1:5000/).

### Usage Guide

- Use the **Subjects** page to add classes you want to track.
- On **Mark** page pick a subject and date, then click the green check or red cross to record presence or absence.
- The **Home** dashboard displays attendance percentages.
- **Timetable** lets you input weekly schedule entries (day, start/end time); the browser will alert you when a class is starting if the page is open.
- **Reports** shows full history per subject.

The app will listen on http://127.0.0.1:5000/ by default. Use your browser to open this address and start tracking attendance.

## Notes

- The application reads `SECRET_KEY` from the environment; set `SECRET_KEY` before deploying (a fallback is present for local testing).
- Data is stored in a local SQLite database `database.db` created automatically (relative path for portability).
