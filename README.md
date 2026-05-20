# LikapimQuotes bot

Final examination project for the academic discipline: **"Python Programming"**.
This application implements a multi-functional hybrid chatbot architecture, integrating local structured storage (SQLite), real-time external Web API processing (OpenWeatherMap), and precise pattern analytics through regular expressions.

## Core Features and System Operations
The bot provides a standardized interface supporting **12 system commands** with comprehensive validation paradigms for anomalous or empty user inputs.

1. `/start` — Initializes user entity session, displays core operations manual.
2. `/help` — Outputs systematic command reference document.
3. `/quote` — Fetches a randomized text block from indexed file system data.
4. `/search <keyword/#hashtag>` — Executes a substring search or a boundaries-aware regular expression lookup.
5. `/sort <length/alpha>` — Organizes the core text database via string boundary criteria or alphabetical sequences.
6. `/top` — Analyzes dataset records and surfaces the top 3 longest text occurrences.
7. `/weather <city>` — Dispatches external JSON request to OpenWeather API to retrieve authenticated weather conditions.
8. `/random_city` — Fallback automation triggering API queries for a pseudo-randomized global location matrix.
9. `/stats` — Connects to local persistent layer to fetch metrics regarding cumulative transaction volume for a given user.
10. `/clear` — Performs structural deletion query (`DELETE`) to clean up relational logs associated with the active identity.
11. `/db_info` — Structural verification displaying abstract polymorphic data classes metadata.
12. Unhandled Inputs Processing — Traps arbitrary inputs and guides the user sequence back to the documentation index.

## Technologies Utilized
* **Core Runtime:** Python 3.10+
* **Framework Interface:** `python-telegram-bot` (v20.x, asynchronous implementation)
* **Networking Layer:** `requests` (external REST API handling)
* **Persistence Tier:** `sqlite3` (relational database storage tracking identity and telemetry metrics)
* **Data Processing Tools:** `re` (regular expressions framework), `python-dotenv` (secure isolation of credentials inside environmental scopes).

## System Architecture Layout
```text
├── bot.py             # Primary application executable entry point
├── database.db        # Relational SQLite file storage (auto-generated on boot)
├── chat_log.txt       # Flat file structural execution logs tracking inputs
├── quotes.txt         # Dataset containing indexed quote items
├── .env               # Configuration manifest for credentials (Tokens & Keys)
├── requirements.txt   # System dependency declaration block
└── README.md          # Project technical documentation
Deployment and Installation Instructions
1. Environment Deployment
Navigate to the directory housing the target code assets:

Bash
cd telegram-bot-project
2. Dependency Resolution
It is recommended to deploy dependencies via a dedicated python virtual environment context (venv). Execute installation:

Bash
pip install -r requirements.txt
3. Environment Variables Configuration
Populate a newly initialized .env configuration file inside the root repository directory with the relevant credentials:

Фрагмент кода
TELEGRAM_TOKEN=your_credential_from_botfather
WEATHER_API_KEY=your_credential_from_openweathermap
4. Text Records File Setup
Verify that a text source layout file named quotes.txt resides in the execution root directory, filled with individual quote strings separated by single newlines.

5. Executing Runtime
Bash
python bot.py
Interface Demonstrations (System Screens)
Placeholder entries to supply during evaluation milestones

Command Execution Lifecycle Overview (/start): [Attach Screen Asset 1]

API Verification Request Sequence (/weather Almaty): [Attach Screen Asset 2]

Database Records Retrieval Telemetry (/stats): [Attach Screen Asset 3]