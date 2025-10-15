import requests
from bs4 import BeautifulSoup
import csv
import re
from datetime import datetime, timedelta
import os

def capitalize_words(text):
    """Capitalize each word properly"""
    return text.lower().title().strip()

def scrape_race_card(url, date_str):
    print(f"🔍 Fetching: {url}")
    r = requests.get(url, timeout=15)
    if r.status_code != 200 or "No Races" in r.text or "No races scheduled" in r.text:
        print(f"⚠️ No data found for {date_str}")
        return None

    soup = BeautifulSoup(r.text, "html.parser")

    # Extract header info like: Race Card - MYSORE - 16 Oct 2025
    header = soup.select_one(".home.headline_home h3.border_bottom")
    if header:
        race_text = header.text.strip()
        match = re.search(r"Race Card\s*-\s*(.+?)\s*-\s*(\d{2}\s\w+\s\d{4})", race_text, re.I)
        race_location = match.group(1).strip() if match else "Unknown"
        race_date = match.group(2).strip() if match else date_str
    else:
        race_location = "Unknown"
        race_date = date_str

    filename = f"{race_location} Race Card {race_date}.csv".replace(":", "-").replace("/", "-")
    print(f"📁 Preparing file: {filename}")

    races = soup.select(".race-card-new")
    if not races:
        print("⚠️ No race details found on page.")
        return None

    data = [["Race", "Country", "Ground", "Time", "Horse Number", "Horse Name", "HR NAME",
             "Horse Jockey", "Horse Trainer", "Horse Age", "Horse Draw"]]

    seen_times = set()  # to avoid duplicate time rows

    for i, race in enumerate(races, start=1):
        race_number = i
        country = soup.select_one(".race-country")
        country = country.text.strip() if country else ""

        ground = soup.select_one(".race-ground")
        ground = ground.text.strip() if ground else ""

        time_el = soup.select_one(f"#race-{i} h4:nth-child(2)")
        race_time = time_el.text.strip() if time_el else ""

        # ✅ Avoid repeating same time for same race
        if race_time in seen_times:
            display_time = ""
        else:
            display_time = race_time
            seen_times.add(race_time)

        rows = race.select("tr.dividend_tr")

        for row in rows:
            no_text = row.select_one("td:nth-child(1)")
            no_text = no_text.text.strip() if no_text else ""
            horse_number = re.sub(r"\(\d+\)", "", no_text).strip()
            draw_match = re.search(r"\((\d+)\)", no_text)
            draw = draw_match.group(1) if draw_match else ""

            horse_el = row.select_one("td:nth-child(3) h5 a")
            horse_name = capitalize_words(horse_el.text) if horse_el else ""

            age_el = row.select_one("td:nth-child(4)")
            age = re.search(r"\d+", age_el.text).group(0) if age_el and re.search(r"\d+", age_el.text) else ""

            trainer = row.select_one("td:nth-child(6)")
            trainer = trainer.text.strip() if trainer else ""

            jockey = row.select_one("td:nth-child(7)")
            jockey = jockey.text.strip() if jockey else ""

            data.append([race_number, country, ground, display_time, horse_number, "",
                         horse_name, jockey, trainer, age, draw])

        # Add a blank row between races for readability
        data.append([""] * 11)

    # Save as CSV
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(data)

    print(f"✅ Saved: {filename}\n")
    return filename


def main():
    base_url = "https://www.indiarace.com/Home/racingCenterEvent?venueId={venue}&event_date={date}&race_type=RACECARD"
    venues = [1, 2, 4, 5, 6, 8]  # Example venue IDs

    today = datetime.now().date()
    scraped_files = []

    # Loop through next 5 days to find available races
    for delta in range(0, 5):
        date = today + timedelta(days=delta)
        date_str = date.strftime("%Y-%m-%d")

        for venue in venues:
            url = base_url.format(venue=venue, date=date_str)
            try:
                file = scrape_race_card(url, date.strftime("%d %b %Y"))
                if file:
                    scraped_files.append(file)
            except Exception as e:
                print(f"⚠️ Error scraping {url}: {e}")

    # Return all file names for Telegram bot
    return scraped_files


if __name__ == "__main__":
    files = main()
    if files:
        print("\n🎉 All race cards downloaded:")
        for f in files:
            print(f"📄 {f}")
    else:
        print("\n❌ No available race cards found for upcoming days.")
