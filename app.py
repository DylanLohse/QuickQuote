"""
app.py - Application tier for QuickQuote (Flask routes).
 
Routes receive requests from the browser, call the business logic
(calculator.py), the data tier (db.py), and the integrations
(emailer.py, CSV export), then send back a page or JSON.
"""
 
import csv
import io
import os
 
from dotenv import load_dotenv
 
# Load .env BEFORE importing modules that read environment variables.
load_dotenv()
 
from flask import (Flask, Response, abort, flash, jsonify, redirect,
                   render_template, request, url_for)
 
import db
from calculator import STATUSES, calculate_estimate, dashboard_stats, validate_quote_form
from emailer import EmailError, send_quote_email
 
app = Flask(__name__)
 
# The secret key signs session cookies (used by flash messages).
# It comes from the environment, never from the code.
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and fill it in.")
 
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "QuickQuote Painting")
 
db.init_db()
print(f" * QuickQuote database: {db.DB_PATH}")
 
@app.context_processor
def inject_globals():
    """Make the business name available in every template."""
    return {"business_name": BUSINESS_NAME}
 
 
# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    """Dashboard: summary stats and the list of saved quotes."""
    quotes = db.list_quotes()
    return render_template("index.html", quotes=quotes, stats=dashboard_stats(quotes))
 
 
@app.route("/quote/new", methods=["GET", "POST"])
def new_quote():
    """Show the form (GET) or validate, calculate and save a quote (POST)."""
    if request.method == "POST":
        details, errors = validate_quote_form(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            # Re-show the form with what the user typed so they don't lose it
            return render_template("new_quote.html", form=request.form), 400
 
        estimate = calculate_estimate(details)
        quote_id = db.create_quote(details, estimate)
        flash("Quote created.", "success")
        return redirect(url_for("view_quote", quote_id=quote_id))
 
    return render_template("new_quote.html", form={})
 
 
@app.route("/quote/<int:quote_id>")
def view_quote(quote_id):
    """Printable estimate for one quote."""
    quote = db.get_quote(quote_id)
    if quote is None:
        abort(404)
    return render_template("quote.html", quote=quote, statuses=STATUSES)
 
 
@app.route("/quote/<int:quote_id>/status", methods=["POST"])
def change_status(quote_id):
    """Update a quote's status (Draft / Sent / Accepted / Declined)."""
    status = request.form.get("status")
    if status not in STATUSES:
        flash("That isn't a valid status.", "error")
    elif db.update_status(quote_id, status):
        flash(f"Quote marked as {status}.", "success")
    else:
        abort(404)
    return redirect(url_for("view_quote", quote_id=quote_id))
 
 
# ---------------------------------------------------------------------------
# Integrations
# ---------------------------------------------------------------------------
@app.route("/quote/<int:quote_id>/email", methods=["POST"])
def email_quote(quote_id):
    """Email the quote to the customer through the SendGrid API."""
    quote = db.get_quote(quote_id)
    if quote is None:
        abort(404)
    try:
        send_quote_email(quote)
    except EmailError as exc:
        flash(str(exc), "error")
    else:
        if quote["status"] == "Draft":
            db.update_status(quote_id, "Sent")
        flash(f"Quote emailed to {quote['customer_email']}.", "success")
    return redirect(url_for("view_quote", quote_id=quote_id))
 
 
@app.route("/export.csv")
def export_csv():
    """Download every quote as a CSV file (opens in Excel / Google Sheets)."""
    quotes = db.list_quotes()
    columns = ["id", "created_at", "status"] + db.FIELDS
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(quotes)
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=quickquote_export.csv"},
    )
 
 
# ---------------------------------------------------------------------------
# JSON API used by the live preview in quote.js
# ---------------------------------------------------------------------------
@app.route("/api/estimate", methods=["POST"])
def api_estimate():
    """Calculate (but don't save) an estimate so the form can show a live total."""
    data = request.get_json(silent=True) or {}
    data.setdefault("customer_name", "preview")   # name isn't needed for a preview
    details, errors = validate_quote_form(data)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 400
    return jsonify({"ok": True, "estimate": calculate_estimate(details)})
    
 
# ---------------------------------------------------------------------------
# Friendly error pages instead of crashes
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404,
                           message="We couldn't find that page or quote."), 404
 
 
@app.errorhandler(500)
def server_error(error):
    return render_template("error.html", code=500,
      message="No quotes yet. Create one now!"), 500
 
if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")