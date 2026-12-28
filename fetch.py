import json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timezone

# search phrase -> skill shown on the site
QUERIES = {"sql": "SQL", "mysql": "SQL", "ms excel": "Excel", "advanced excel": "Excel",
           "power bi": "BI / Looker", "looker": "BI / Looker", "tableau": "BI / Looker", "python": "Python"}
ENTRY = "fresher trainee graduate intern junior entry"

SENIOR = re.compile(r"\b(senior|sr|lead|manager|head|architect|principal)\b", re.I)
DEGREE = re.compile(r"\b(b\.?\s?tech|b\.e\b|m\.?\s?tech|mba|pgdm|chartered accountant)", re.I)
CA = re.compile(r"\bCA\b")  # case-sensitive
OPEN = re.compile(r"any (graduate|degree|discipline|stream)", re.I)
YEARS = re.compile(r"(\d+)\s*(?:\+|-|–|to)?\s*\d*\s*\+?\s*(?:years?|yrs?)\b", re.I)

REMOTE = re.compile(r"\b(remote|work from home|wfh)\b", re.I)

def suitable(title, text):
    full = f"{title} {text}"
    if SENIOR.search(title):
        return False
    if (DEGREE.search(full) or CA.search(full)) and not OPEN.search(full):
        return False
    return not any(2 <= int(n) <= 15 for n in YEARS.findall(full))

def search(phrase):
    params = {"app_id": os.environ["ADZUNA_APP_ID"], "app_key": os.environ["ADZUNA_APP_KEY"],
              "what": phrase, "what_or": ENTRY, "results_per_page": 50,
              "max_days_old": 14, "sort_by": "date"}
    url = "https://api.adzuna.com/v1/api/jobs/in/search/1?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)["results"]

def clean(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()

def main():
    jobs = {}
    searches = list(QUERIES.items()) + [(p + " remote", s) for p, s in QUERIES.items()]
    for phrase, skill in searches:
        for j in search(phrase):
            title, text = clean(j.get("title")), clean(j.get("description"))
            if not suitable(title, text):
                continue
            company = j.get("company", {}).get("display_name", "Company not listed")
            place = j.get("location", {}).get("display_name", "India")
            key = (title.lower(), company.lower(), place.lower())
            job = jobs.setdefault(key, {"title": title, "company": company, "place": place,
                                        "text": text, "url": j["redirect_url"],
                                        "date": j.get("created", "")[:10], "skills": [],
                                        "remote": bool(REMOTE.search(f"{title} {text} {place}"))})
            if skill not in job["skills"]:
                job["skills"].append(skill)
        time.sleep(3)  # stay under the per-minute limit
    out = {"updated": datetime.now(timezone.utc).isoformat(),
           "jobs": sorted(jobs.values(), key=lambda x: x["date"], reverse=True)}
    with open("site/jobs.json", "w") as f:
        json.dump(out, f)
    print(len(jobs), "jobs saved")

if __name__ == "__main__":
    main()
