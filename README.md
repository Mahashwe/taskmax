# Taskmax

Taskmax is an AI-powered task management app for creating and tracking tasks. Its Gemini integration can analyze a task and suggest its priority, effort, and implementation steps.

## Run locally

1. Install dependencies with `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and add your Gemini API key.
3. Run `python manage.py migrate`, then `python manage.py runserver`.
4. Open http://127.0.0.1:8000/.
