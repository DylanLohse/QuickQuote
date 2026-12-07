"""
calculator.py - Business logic for QuickQuote.
 
This file has NO Flask code in it. It only knows how to:
  1. validate raw form input, and
  2. turn valid input into a priced estimate.
 
Keeping it separate means the same logic is used by the form submit,
the live-preview API, and could be unit tested on its own.
"""
 
import math
 
# ---------------------------------------------------------------------------
# Business rules (the painter's pricing assumptions)
# ---------------------------------------------------------------------------
DOOR_SQFT = 21            # a standard 3' x 7' door
WINDOW_SQFT = 15          # a typical 3' x 5' window
COVERAGE_SQFT_PER_GAL = 350
LABOR_SQFT_PER_HOUR = 150
LABOR_RATE = 45.00        # dollars per hour
SUPPLIES_FLAT = 25.00     # tape, plastic, rollers, etc. per room
MARKUP = 0.15             # 15% business markup
TAX_RATE = 0.0825         # sales tax on materials only
 
PAINT_PRICES = {"standard": 32.00, "premium": 55.00}
 
# Prep work multiplies labor time (scraping, patching, sanding).
PREP_MULTIPLIERS = {"light": 1.0, "moderate": 1.25, "heavy": 1.5}
 
STATUSES = ["Draft", "Sent", "Accepted", "Declined"]
 
 
def _to_number(raw, label, errors, minimum, maximum, whole=False):
    """Convert a form string to a number, recording a friendly error if it fails."""
    try:
        value = int(raw) if whole else float(raw)
    except (TypeError, ValueError):
        errors.append(f"{label} must be a {'whole ' if whole else ''}number.")
        return None
    if value < minimum or value > maximum:
        errors.append(f"{label} must be between {minimum} and {maximum}.")
        return None
    return value
 
 
def validate_quote_form(form):
    """
    Check every field from the submitted form.
    Returns (clean_data, errors). If errors is non-empty, clean_data is None.
    """
    errors = []
 
    customer_name = (form.get("customer_name") or "").strip()
    customer_email = (form.get("customer_email") or "").strip()
    address = (form.get("address") or "").strip()
 
    if not customer_name:
        errors.append("Customer name is required.")
    elif len(customer_name) > 100:
        errors.append("Customer name must be 100 characters or fewer.")
 
    if customer_email and ("@" not in customer_email or "." not in customer_email.split("@")[-1]):
        errors.append("Customer email doesn't look like a valid address.")
 
    if len(address) > 200:
        errors.append("Address must be 200 characters or fewer.")
 
    length = _to_number(form.get("room_length"), "Room length", errors, 1, 200)
    width = _to_number(form.get("room_width"), "Room width", errors, 1, 200)
    height = _to_number(form.get("wall_height"), "Wall height", errors, 6, 30)
    doors = _to_number(form.get("num_doors"), "Number of doors", errors, 0, 20, whole=True)
    windows = _to_number(form.get("num_windows"), "Number of windows", errors, 0, 50, whole=True)
    coats = _to_number(form.get("coats"), "Coats", errors, 1, 4, whole=True)
 
    paint_grade = form.get("paint_grade", "standard")
    if paint_grade not in PAINT_PRICES:
        errors.append("Please choose a valid paint grade.")
 
    prep_level = form.get("prep_level", "light")
    if prep_level not in PREP_MULTIPLIERS:
        errors.append("Please choose a valid prep level.")
 
    include_ceiling = form.get("include_ceiling") in ("on", "true", "1", True)
 
    # A room can't have so many doors/windows that there is no wall left.
    if not errors:
        wall_area = 2 * (length + width) * height
        openings = doors * DOOR_SQFT + windows * WINDOW_SQFT
        if openings >= wall_area:
            errors.append("Doors and windows take up more space than the walls. Check the numbers.")
 
    if errors:
        return None, errors
 
    return {
        "customer_name": customer_name,
        "customer_email": customer_email,
        "address": address,
        "room_length": length,
        "room_width": width,
        "wall_height": height,
        "num_doors": doors,
        "num_windows": windows,
        "coats": coats,
        "paint_grade": paint_grade,
        "prep_level": prep_level,
        "include_ceiling": include_ceiling,
    }, []
 
 
def calculate_estimate(data):
    """
    Turn validated job details into a full price breakdown.
    Returns a dict of numbers that gets saved with the quote.
    """
    # 1. Paintable area
    wall_area = 2 * (data["room_length"] + data["room_width"]) * data["wall_height"]
    openings = data["num_doors"] * DOOR_SQFT + data["num_windows"] * WINDOW_SQFT
    paint_area = wall_area - openings
    if data["include_ceiling"]:
        paint_area += data["room_length"] * data["room_width"]
 
    # 2. Materials: you can't buy part of a gallon, so round UP
    gallons = math.ceil(paint_area * data["coats"] / COVERAGE_SQFT_PER_GAL)
    paint_cost = gallons * PAINT_PRICES[data["paint_grade"]]
    materials = paint_cost + SUPPLIES_FLAT
 
    # 3. Labor: each extra coat is another pass; prep slows the job down
    base_hours = paint_area * data["coats"] / LABOR_SQFT_PER_HOUR
    labor_hours = round(base_hours * PREP_MULTIPLIERS[data["prep_level"]], 1)
    labor_cost = labor_hours * LABOR_RATE
 
    # 4. Pricing
    subtotal = materials + labor_cost
    markup = subtotal * MARKUP
    tax = materials * TAX_RATE
    total = subtotal + markup + tax
 
    return {
        "paint_area": round(paint_area, 1),
        "gallons": gallons,
        "paint_cost": round(paint_cost, 2),
        "supplies_cost": SUPPLIES_FLAT,
        "labor_hours": labor_hours,
        "labor_cost": round(labor_cost, 2),
        "subtotal": round(subtotal, 2),
        "markup": round(markup, 2),
        "tax": round(tax, 2),
        "total": round(total, 2),
    }
 
 
def dashboard_stats(quotes):
    """Summary numbers for the home page: pipeline value and win rate."""
    accepted = [q for q in quotes if q["status"] == "Accepted"]
    decided = [q for q in quotes if q["status"] in ("Accepted", "Declined")]
    open_quotes = [q for q in quotes if q["status"] in ("Draft", "Sent")]
    return {
        "count": len(quotes),
        "won_value": round(sum(q["total"] for q in accepted), 2),
        "open_value": round(sum(q["total"] for q in open_quotes), 2),
        "win_rate": round(100 * len(accepted) / len(decided)) if decided else None,
    }
 
 
if __name__ == "__main__":
    # Quick manual test: python calculator.py
    sample = {
        "customer_name": "Test", "room_length": "12", "room_width": "14",
        "wall_height": "8", "num_doors": "1", "num_windows": "2", "coats": "2",
        "paint_grade": "standard", "prep_level": "light", "include_ceiling": "on",
    }
    clean, errs = validate_quote_form(sample)
    print(errs or calculate_estimate(clean))