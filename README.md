# untis-gcal-sync

A Python-based solution to automatically sync WebUntis school timetables to Google Calendar. Features both a backend API and a Vue.js frontend for easy configuration and management.

## Overview

**untis-gcal-sync** fetches student timetables from WebUntis (a school schedule management system) and synchronizes them into Google Calendar. This allows students and parents to see lessons, teacher assignments, and schedule changes directly in their calendar application.

### Key Features
- Automatic timetable synchronization from WebUntis to Google Calendar
- Support for multiple students/kids
- Customizable calendar names and labels (supports multiple languages)
- Web UI for configuration and sync management
- REST API backend
- Duplicate event detection and cleanup
- Automatic removal of past events

## Project Structure

```
├── backend/              # FastAPI backend application
│   └── app/
│       ├── api/         # Route handlers
│       ├── models/      # Data models and DTOs
│       ├── services/    # Business logic (sync, config, etc.)
│       └── storage/     # Persistent storage
├── frontend/            # Vue.js web UI
│   └── src/
│       ├── components/  # Reusable components
│       ├── stores/      # Pinia state management
│       ├── views/       # Page views
│       └── api/         # Frontend API client
├── tests/               # Test suite
├── sync.py              # CLI script for headless syncing
├── gcal.py              # Google Calendar utilities
├── untis.py             # WebUntis API utilities
└── config.toml          # Configuration (gitignored)
```

## Installation

### Prerequisites
- Python 3.9+
- Node.js 18+ (for frontend)
- Google API credentials (see [Configuration](#configuration) section)

### Backend Setup

1. **Create a Python virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install frontend dependencies (optional, unless building the UI):**
   ```bash
   cd frontend
   npm install
   cd ..
   ```

### Configuration

Before running the application, you need to set up configuration files:

#### 1. Create `config.toml`

Copy the example configuration and fill in your details:

```bash
cp config.example.toml config.toml
```

Edit `config.toml` with:
- **timezone**: Your timezone (e.g., "Europe/Berlin")
- **labels**: Custom names for calendar and events
- **kids**: Array of students with:
  - `name`: Student name (used in calendar name)
  - `server`: WebUntis server URL (e.g., "xyz.webuntis.com")
  - `school`: School name from WebUntis URL parameter
  - `username`: WebUntis login username
  - `password`: WebUntis login password
  - `student`: Either "self" (for student login) or numeric student ID (for parent login)

Example:
```toml
timezone = "Europe/Berlin"

[labels]
calendar_prefix = "Timetable"
cancelled_suffix = " (cancelled)"
teacher_label = "Teacher"
unknown_subject = "Lesson"

[[kids]]
name = "Anna"
server = "xyz.webuntis.com"
school = "my-school-name"
username = "anna"
password = "secret"
student = "self"
```

#### 2. Set up Google API Credentials

You need OAuth 2.0 credentials to access Google Calendar API:

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable the **Google Calendar API**
4. Create an **OAuth 2.0 Desktop Application** credential
5. Download the credentials and save as `credentials.json` in the repo root

Alternatively, copy and modify the example:
```bash
cp credentials.example.json credentials.json
```

Then fill in:
- `client_id`: Your Google API client ID
- `project_id`: Your Google Cloud project ID
- `client_secret`: Your Google API client secret

The app will request permissions to read/write Google Calendar on first run.

## Running the Application

### Option 1: Web UI (Recommended for first-time setup)

**Terminal 1 - Start the backend API:**
```bash
source venv/bin/activate  # Activate virtual environment
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 - Start the frontend dev server:**
```bash
cd frontend
npm install  # (if not done yet)
npm run dev
```

Then open your browser to `http://localhost:5173` (or the port shown by Vite).

### Option 2: Command-line Sync (Headless)

For automated syncing without the UI:

```bash
source venv/bin/activate
python sync.py                       # Sync all configured kids
python sync.py --week 0              # Sync current week
python sync.py --week 1 --weeks 3    # Sync next 3 weeks
python sync.py --dry-run             # Preview without changes
python sync.py --keep-past           # Skip cleaning up past events
python sync.py --prune-all           # Also delete manual events
python sync.py students              # List available student IDs (for parent logins)
python sync.py -v                    # Verbose logging
```

## Running Tests

### Backend Tests

**Note:** Run tests from the repository root with the virtual environment activated.

```bash
source venv/bin/activate

# Run all backend tests (run individually by module)
python -m unittest tests.test_untis tests.test_gcal
python -m unittest tests.backend.test_config_service tests.backend.test_sync_service tests.backend.test_api

# Or run specific test modules
python -m unittest tests.test_untis
python -m unittest tests.test_gcal
python -m unittest tests.backend.test_config_service
python -m unittest tests.backend.test_sync_service
python -m unittest tests.backend.test_api

# Or run a single test class
python -m unittest tests.test_untis.WeekRangeTests
```

### Frontend Tests

```bash
cd frontend
npm run test
```

## Building the Frontend

To build the production frontend bundle:

```bash
cd frontend
npm run build
```

The built files will be in `frontend/dist/` and are automatically served by the backend when running.

## Environment Variables

Optional environment variables to configure:

- `UNTIS_SYNC_ALLOWED_HOSTS`: Comma-separated list of allowed hostnames for the API (default: `localhost,127.0.0.1,testserver`)

## Troubleshooting

### Module Not Found / Dependency Issues

If you encounter `MODULE_NOT_FOUND` or similar dependency errors, perform a clean reinstall:

**For the backend:**
```bash
rm -rf venv
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**For the frontend:**
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

### "No module named 'untis'" or "No module named 'gcal'"
- Ensure you're running commands from the repo root
- Verify virtual environment is activated: `source venv/bin/activate`

### Google Calendar permissions denied
- Delete `token.json` and re-authenticate
- Verify `credentials.json` has correct credentials
- Check that Google Calendar API is enabled in Google Cloud Console

### No events synced
- Run `python sync.py students` to verify student login works
- Check `config.toml` has correct WebUntis credentials
- Run `python sync.py -v` for detailed logging

### Events not appearing in calendar
- Check that the calendar was created (should be named like "Timetable Anna")
- Verify timezone in `config.toml` matches your location
- Run `python sync.py --dry-run` to see what would be synced

### Frontend build fails
- Delete `frontend/node_modules` and `frontend/package-lock.json`
- Run `npm install` and `npm run build` again
- Ensure Node.js 18+ is installed: `node --version`

## API Documentation

When running the backend, FastAPI's automatic API documentation is available at:
- Interactive docs: `http://localhost:8000/docs` (Swagger UI - **disabled in production**)
- ReDoc: `http://localhost:8000/redoc` (**disabled in production**)

Main API endpoints:
- `GET /api/status` - Sync status and history
- `GET /api/config` - Current configuration
- `POST /api/config` - Update configuration
- `POST /api/sync` - Trigger synchronization
- `POST /api/auth/login` - Google OAuth login
- `GET /api/auth/callback` - OAuth callback

## License

See LICENSE file

## Contributing

Contributions welcome! Please ensure tests pass before submitting PRs.
