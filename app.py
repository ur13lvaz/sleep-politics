
## Tools for the app to use 
## THis uses the census key API to allow python to access the census
## Request will allow us to read through the data. 
from flask import Flask, jsonify, request
import requests 
import os 


# Create the web server object. 
# APP =  Flask that connects our folder and url paths 
app = Flask(__name__, static_folder="static", static_url_path="")
# Create an oject name census_key which is a string that holds
# Our API key for the census data. 
# Include the yeay so we use the most recent data 
# Numbers come from the ACS American Community Survey 
# This survey runs every year and collects data on 
CENSUS_KEY = os.environ.get("CENSUS_KEY", "")    # optional: paste your key between the quotes
YEAR = 2024 #The most recent year of data available from the ACS     


# Creae a list of variables that we want to use from the census data. 
# Each of the points is a variable 
# Name is the name of the area
# There is then 3 points, mediam household income, commute time, departure tim, and those leaving at 12:00 - 4:59 a.m. 
VARIABLES = [
    "NAME",
    "B19013_001E",                                  # median household income
    "B08303_001E", "B08303_011E", "B08303_012E", "B08303_013E",  # commute time bins
    "B08302_001E", "B08302_002E",                   # departure time bins
]

# Create the to_number function which will convert the data from the list to numbesrs 
# Also runs a check to make sure that the data is valid and not negative or null 
# With if statements 
def to_number(value):
    """Census sends numbers as text; bad/missing data shows up as null or negative numbers."""
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None

# SLEEP-SCORE SETTINGS (change these to tune the score)
WEIGHTS = {"commute": 0.40, "schedule": 0.35, "income": 0.25}   # must add up to 1.0



# HELPER: turn a raw value into a 0-100 sub-score

# "best" is the value that earns 100, "worst" is the value that earns 0.
# Anything in between scales linearly; anything beyond is capped at 0 or 100.
def scale(value, worst, best):
    s = (value - worst) / (best - worst) * 100
    return max(0, min(100, s))



# HELPER: calculate the final Sleep-Score

def calc_sleep_score(income, long_commute_pct, overnight_pct):
    parts = {
        "commute":  scale(long_commute_pct, worst=40, best=0),        # 0% long commutes = 100, 40%+ = 0
        "schedule": scale(overnight_pct, worst=10, best=0),           # 0% overnight starts = 100, 10%+ = 0
        "income":   scale(income, worst=30000, best=120000),          # $120k+ = 100, $30k or less = 0
    }
    total = sum(parts[k] * WEIGHTS[k] for k in parts)                 # weighted average
    score = round(total)

    if score >= 70:
        label = "Higher"
    elif score >= 45:
        label = "Moderate"
    else:
        label = "Lower"

    return score, label, {k: round(v) for k, v in parts.items()}

# ---------------------------------------------------------------------
# HELPER: look up the city and state for a ZIP code
# ---------------------------------------------------------------------
# Uses a free ZIP lookup service. Returns something like "Austin, TX",
# or None if the lookup fails (so the app still works without it).
def get_place(zip_code):
    try:
        r = requests.get(f"https://api.zippopotam.us/us/{zip_code}", timeout=10)
        if r.status_code != 200:
            return None
        place = r.json()["places"][0]                       # first match for this ZIP
        return f"{place['place name']}, {place['state abbreviation']}"
    except Exception:
        return None

# NEW TO ME 
# This is router, connects a web address to a function. When the browser 
# Asks for "/" (the main page), this function runs and sens back 
# inde.html 
@app.route("/")
def home():
    return app.send_static_file("index.html")

# This is another router, this routes the address to script.js 
# the main logic of the program
@app.route("/api/lookup")

# We initialize a new function called lookup. This function will 
# Take the zip code from the user and make sure that it is actually valid 
# before continuing to the next step. 
def lookup():
    zip_code = request.args.get("zip", "").strip()
    if not (zip_code.isdigit() and len(zip_code) == 5):
        return jsonify(error="Please enter a 5-digit ZIP code.")

    # Build the web address by hand so the spaces are encoded the way the Census expects
    url = (
        f"https://api.census.gov/data/{YEAR}/acs/acs5"
        f"?get={','.join(VARIABLES)}"
        f"&for=zip%20code%20tabulation%20area:{zip_code}"
    )   
    if CENSUS_KEY:
        url += f"&key={CENSUS_KEY}" #Attatchhes the key to the end of the url

    #We build around the cesus and ask for the data 
    try:                                           #Attempting to  retrieve abnything with no crash
        response = requests.get(url, timeout=15)
        print("STATUS:", response.status_code)
        print("BODY:", response.text[:300])
        header, row = response.json()
    except Exception as e:       #If something goes wrong, we return error
        print("ERROR:", e)
        return jsonify(error="Could not get data from the Census for that ZIP code.")

    # Create the dictionary d that will be used to  hold the data from the census
    # Looking up values by name.
    d = dict(zip(header, row))

    # This section will pull out the numbers and do the calculations for the data
    # The to number function is used to convert the data from the list to number values 
    income = to_number(d["B19013_001E"])
    commute_total = to_number(d["B08303_001E"]) #sums up the values for the long commute times 
    long_commute = sum(to_number(d[v]) or 0 for v in ("B08303_011E", "B08303_012E", "B08303_013E"))
    depart_total = to_number(d["B08302_001E"])
    overnight = to_number(d["B08302_002E"])
    # We read the information from income, commute total, depart total, and overnight stay 
    # we return that there was not enough information to make a decisnion
    if None in (income, commute_total, depart_total, overnight) or commute_total == 0 or depart_total == 0:
       return jsonify(error="Not enough data for that ZIP code.")

    # Percentages (calculated once so the score uses the same numbers we display)
    long_commute_pct = round(100 * long_commute / commute_total, 1)
    overnight_pct = round(100 * overnight / depart_total, 1)

    # Sleep-Score
    score, label, parts = calc_sleep_score(income, long_commute_pct, overnight_pct)

    return jsonify(
        name=d["NAME"],
        place=get_place(zip_code),  # Adding the zip code to the list
        income=int(income),
        long_commute=long_commute_pct,
        overnight_start=overnight_pct,
        score=score,
        score_label=label,
        parts=parts,
    )




# Allows the app to run in debug mode. 
if __name__ == "__main__":
    app.run(debug=True)