# Taskmax

Taskmax is a lightweight task management app with optional AI-assisted planning. Create and track development tasks, then ask Google Gemini to estimate effort, recommend a priority, and suggest implementation steps.

## Features

- Create, edit, complete, and delete tasks.
- Completed tasks cannot be edited or analyzed from the task list until marked incomplete.
- Assign a priority of High, Medium, or Low.
- Require task titles longer than 5 characters and descriptions longer than 10 characters.
- Analyze a task with Gemini to get a suggested priority, estimated hours, three implementation steps, and a short explanation.
- Cache the latest analysis with the task; editing its title or description clears the outdated analysis.
- Use the web interface or the JSON REST API.

## Requirements

- Python 3.10 or newer
- A Google Gemini API key to use AI analysis

## Run locally

### 1. Get the code and create a virtual environment

```powershell
git clone https://github.com/Mahaswetha20/taskmax.git
cd taskmax
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, you can invoke the environment's Python directly with `.\.venv\Scripts\python.exe`.

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example file and add your Gemini API key:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
DJANGO_SECRET_KEY=replace-with-a-local-development-secret
DJANGO_DEBUG=True
```

`GEMINI_API_KEY` is needed only for AI analysis. Keep your real `.env` private; it is excluded from Git.

### 4. Initialize the database and start the app

```powershell
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Using the app

Create a task with a title and description, then update its priority or completion status from the task list. Choose **Analyze with AI** to request a Gemini analysis. The result includes:

- Suggested priority: High, Medium, or Low
- Estimated effort in hours
- Three concrete implementation steps
- A brief reason for the suggested priority

The latest analysis is saved with the task and can be viewed again. Changing the title or description clears that cached result so it does not describe outdated task details. A configured Gemini API key is required to generate a new analysis.

## REST API

All API responses and request bodies use JSON. Task objects contain `id`, `title`, `description`, `priority`, `completed`, `created_at`, and `ai_analysis`. The task list is ordered newest first.

`GET /api/tasks/` returns up to five tasks per page in a paginated response containing `count`, `next`, `previous`, and `results`. Use the `page` query parameter to request another page, for example `/api/tasks/?page=2`.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/tasks/` | List tasks |
| `POST` | `/api/tasks/` | Create a task |
| `GET` | `/api/tasks/<id>/` | Retrieve a task |
| `PUT` | `/api/tasks/<id>/` | Replace task fields |
| `PATCH` | `/api/tasks/<id>/` | Update selected task fields |
| `DELETE` | `/api/tasks/<id>/` | Delete a task |
| `GET` | `/api/tasks/<id>/analysis/` | Retrieve the cached analysis |
| `POST` | `/api/tasks/<id>/analyze/` | Generate and save a new AI analysis |

Example: create a task

```http
POST /api/tasks/
Content-Type: application/json

{
  "title": "Add password reset",
  "description": "Allow users to request a password reset email.",
  "priority": "Medium",
  "completed": false
}
```

The analyze endpoint returns `suggested_priority`, `estimated_hours`, `steps`, `reason`, and `generated_at`. If AI analysis fails, it returns an error response with HTTP `502`.

## Run tests

```powershell
python manage.py test
```

The test suite mocks Gemini requests, so tests do not require a Gemini API key or external network access.

## Project structure

```text
core/                   Django project configuration and root URLs
tasks/                  Task app, API, Gemini integration, and migrations
tasks/templates/tasks/  HTML templates for the web interface
tasks/static/tasks/     Frontend JavaScript and CSS
manage.py               Django management commands
requirements.txt        Python dependencies
```

## Notes

- Tasks are stored in a local SQLite database (`db.sqlite3`).
- AI requests are made by the Django backend; the Gemini API key is not sent to the browser.
- This project is configured for local development. It has no user authentication, and its API is publicly accessible by default. Before deploying it or exposing it to a network, configure production Django settings and add appropriate access controls.
