# QuickQuote: Painting Estimates in Under a Minute
 
QuickQuote is a Flask web app for small house-painting businesses. A painter enters a room's size, doors, windows, coats, paint grade and prep level. The app works out paintable square footage, gallons of paint, labor hours and a full price with markup and tax. Each quote is saved, can be printed or saved as a PDF, emailed straight to the customer, tracked from Draft to Accepted, and exported to CSV.
 
**The problem it solves:** Many small painting contractors still price jobs with a notepad and calculator. Quotes go out late, the math is inconsistent, and slow responses lose jobs to competitors. QuickQuote makes pricing consistent and gets a professional estimate to the customer while the painter is still on site.
 

 
## Features
 
- **Live estimate:** the price updates as you type, calculated by the server
- **Consistent pricing:** square footage, paint coverage, labor rate, prep difficulty, markup and tax all applied the same way every time
- **Saved quotes (SQLite):** with a dashboard showing open pipeline, won work and win rate
- **Status tracking:** Draft → Sent → Accepted / Declined
- **Printable estimate:** a clean print layout (use the browser's "Save as PDF")
- **Email to customer:** through the SendGrid API
- **CSV export:** of every quote, for Excel or Google Sheets
- **Works on phones and computers**
 
## Tech stack
 
| Tier | Technology | Files |
|---|---|---|
| Presentation | Jinja templates, custom CSS, JavaScript | `templates/`, `static/style.css`, `static/quote.js` |
| Application | Python + Flask | `app.py`, `calculator.py`, `emailer.py` |
| Data | SQLite | `db.py`, `quickquote.db` (created automatically) |
| Integration | SendGrid email API, CSV export | `emailer.py`, `/export.csv` route |
 
## Installation
 
1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR-USERNAME/quickquote.git
   cd quickquote
   ```
 
2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```
 
3. **Install the dependencies**
   ```bash
   pip install -r requirements.txt
   ```
 
4. **Set up environment variables**
   ```bash
   cp .env.example .env      # Windows: copy .env.example .env
   ```
   Then open `.env` and fill in the real values (see below).
 
5. **Run the app**
   ```bash
   python app.py
   ```
   Open http://127.0.0.1:5000 in your browser. The database is created on first run.
 
## Environment variables
 
| Variable | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | Yes | Signs session cookies for flash messages. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"` |
| `BUSINESS_NAME` | No | Shown on estimates and emails (default: "QuickQuote Painting") |
| `SENDGRID_API_KEY` | For email | API key from [SendGrid](https://sendgrid.com) (free tier) |
| `SENDER_EMAIL` | For email | A sender address you've verified in SendGrid |
| `DATABASE_PATH` | No | Where the SQLite file is stored (default: `quickquote.db`) |
| `FLASK_DEBUG` | No | Set to `1` during development |
 
The `.env` file is listed in `.gitignore` and is never committed. Only `.env.example`, with placeholder values, is in the repository.
 
### Setting up SendGrid (for the email feature)
1. Create a free account at sendgrid.com
2. Go to **Settings → Sender Authentication** and verify a single sender email
3. Go to **Settings → API Keys**, create a key with "Mail Send" access, and paste it into `.env`
 
The rest of the app works without SendGrid. If the key is missing, the Email button shows a friendly message instead of crashing.
 
## Routes
 
| Method | Route | What it does |
|---|---|---|
| GET | `/` | Dashboard with stats and all quotes |
| GET, POST | `/quote/new` | Show the form / validate, calculate and save a quote |
| GET | `/quote/<id>` | Printable estimate |
| POST | `/quote/<id>/status` | Update the quote's status |
| POST | `/quote/<id>/email` | Email the quote via SendGrid |
| GET | `/export.csv` | Download all quotes as CSV |
| POST | `/api/estimate` | JSON price preview used by the form |
 
## Security
 
- Secrets are loaded from environment variables with `python-dotenv` and `os.getenv()`, never hard-coded
- All SQL uses `?` placeholders to prevent SQL injection
- Input is validated in JavaScript for quick feedback **and** in Python, since browser checks can be bypassed
- Jinja auto-escapes output, and JavaScript uses `textContent`, which prevents HTML/script injection
- The browser never calls an outside service; SendGrid is called only from the Flask server
- Custom 404/500 pages, so errors show a friendly message instead of a stack trace
 
## Project structure
 
```
quickquote/
├── app.py              # Flask routes (application tier)
├── calculator.py       # Validation + pricing logic
├── db.py               # SQLite data access (data tier)
├── emailer.py          # SendGrid integration
├── templates/          # Jinja templates (base layout + pages)
├── static/             # style.css, quote.js
├── docs/               # architecture diagram
├── .env.example        # Variable names with placeholder values
├── .gitignore
└── requirements.txt
```