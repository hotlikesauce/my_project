import sqlite3

# Connect to SQLite database
conn = sqlite3.connect('data.db')
cursor = conn.cursor()

# Create table without a separate primary key
cursor.execute('''
CREATE TABLE IF NOT EXISTS venue_ids (
    team_id INTEGER,
    home_team_id INTEGER,
    venue_id INTEGER UNIQUE,
    venue_name TEXT,
    venue_city TEXT,
    venue_state TEXT,
    timezone TEXT
)
''')

# First set of venues (INSERT OR IGNORE)
venues_ignore = [
    (None, None, 2455, 'Wembley Stadium', 'London', None, 'Europe/London'),
    (None, None, 1850, 'Estadio Azteca', 'Mexico City', None, 'America/Mexico_City'),
    (None, None, 5128, 'Twickenham Stadium', 'London', None, 'Europe/London'),
    (None, None, 5534, 'Tottenham Hotspur Stadium', 'London', None, 'Europe/London'),
    (None, None, 1775, 'Allianz Arena', 'Munich', None, 'Europe/Berlin'),
    (None, None, 1875, 'Frankfurt Stadium', 'Frankfurt', None, 'Europe/Berlin'),
    (None, None, 8748, 'Corinthians Arena', 'Sao Paulo', None, 'America/Sao_Paulo'),
    (None, None, 7696, 'Olympic Stadium Berlin', 'Berlin', None, 'Europe/Berlin'),
    (None, None, 1353, 'Santiago Bernabéu', 'Madrid', None, 'Europe/Madrid'),
    (None, None, 4737, 'Croke Park', 'Dublin', None, 'Europe/Dublin')
]

cursor.executemany('''
INSERT OR IGNORE INTO venue_ids
(team_id, home_team_id, venue_id, venue_name, venue_city, venue_state, timezone)
VALUES (?, ?, ?, ?, ?, ?, ?)
''', venues_ignore)

# Second set of venues (INSERT OR REPLACE)
venues_replace = [
    (None, 18, 3493, 'Caesars Superdome', 'New Orleans', 'LA', 'America/Chicago'),
    (None, 14, 3494, "The Dome at America's Center", 'St. Louis', 'MO', 'America/Chicago'),
    (None, 1, 3495, 'Georgia Dome', 'Atlanta', 'GA', 'America/New_York'),
    (None, 12, 3622, 'GEHA Field at Arrowhead Stadium', 'Kansas City', 'MO', 'America/Chicago'),
    (None, 29, 3628, 'Bank of America Stadium', 'Charlotte', 'NC', 'America/New_York'),
    (None, 26, 3673, 'Lumen Field', 'Seattle', 'WA', 'America/Los_Angeles'),
    (None, 5, 3679, 'Huntington Bank Field', 'Cleveland', 'OH', 'America/New_York'),
    (None, 6, 3687, 'AT&T Stadium', 'Arlington', 'TX', 'America/Chicago'),
    (None, 18, 3712, 'EverBank Stadium', 'Jacksonville', 'FL', 'America/New_York'),
    (None, 28, 3719, 'Northwest Stadium', 'Landover', 'MD', 'America/New_York'),
    (None, 8, 3727, 'Ford Field', 'Detroit', 'MI', 'America/Detroit'),
    (None, 17, 3738, 'Gillette Stadium', 'Foxborough', 'MA', 'America/New_York'),
    (None, 23, 3752, 'Acrisure Stadium', 'Pittsburgh', 'PA', 'America/New_York'),
    (None, 9, 3798, 'Lambeau Field', 'Green Bay', 'WI', 'America/Chicago'),
    (None, 21, 3806, 'Lincoln Financial Field', 'Philadelphia', 'PA', 'America/New_York'),
    (None, 10, 3810, 'Nissan Stadium', 'Nashville', 'TN', 'America/Chicago'),
    (None, 11, 3812, 'Lucas Oil Stadium', 'Indianapolis', 'IN', 'America/Indiana/Indianapolis'),
    (None, 33, 3814, 'M&T Bank Stadium', 'Baltimore', 'MD', 'America/New_York'),
    (None, 19, 3839, 'MetLife Stadium', 'East Rutherford', 'NJ', 'America/New_York'),
    (None, 13, 3867, 'Oakland Coliseum', 'Oakland', 'CA', 'America/Los_Angeles'),
    (None, 4, 3874, 'Paycor Stadium', 'Cincinnati', 'OH', 'America/New_York'),
    (None, 2, 3883, 'Highmark Stadium', 'Orchard Park', 'NY', 'America/New_York'),
    (None, 27, 3886, 'Raymond James Stadium', 'Tampa', 'FL', 'America/New_York'),
    (None, 34, 3891, 'NRG Stadium', 'Houston', 'TX', 'America/Chicago'),
    (None, 24, 3932, 'SDCCU Stadium', 'San Diego', 'CA', 'America/Los_Angeles'),
    (None, 3, 3933, 'Soldier Field', 'Chicago', 'IL', 'America/Chicago'),
    (None, 7, 3937, 'Empower Field at Mile High', 'Denver', 'CO', 'America/Denver'),
    (None, 15, 3948, 'Hard Rock Stadium', 'Miami Gardens', 'FL', 'America/New_York'),
    (None, 16, 3953, 'Huntington Bank Stadium', 'Minneapolis', 'MN', 'America/Chicago'),
    (None, 22, 3970, 'State Farm Stadium', 'Glendale', 'AZ', 'America/Phoenix'),
    (None, 25, 4738, "Levi's Stadium", 'Santa Clara', 'CA', 'America/Los_Angeles'),
    (None, 14, 477, 'Los Angeles Memorial Coliseum', 'Los Angeles', 'CA', 'America/Los_Angeles'),
    (None, 16, 5239, 'U.S. Bank Stadium', 'Minneapolis', 'MN', 'America/Chicago'),
    (None, 1, 5348, 'Mercedes-Benz Stadium', 'Atlanta', 'GA', 'America/New_York'),
    (None, 24, 538, 'Dignity Health Sports Park', 'Carson', 'CA', 'America/Los_Angeles'),
    (None, 13, 6501, 'Allegiant Stadium', 'Las Vegas', 'NV', 'America/Los_Angeles'),
    (None, 14, 7065, 'SoFi Stadium', 'Inglewood', 'CA', 'America/Los_Angeles')
]

cursor.executemany('''
INSERT OR REPLACE INTO venue_ids
(team_id, home_team_id, venue_id, venue_name, venue_city, venue_state, timezone)
VALUES (?, ?, ?, ?, ?, ?, ?)
''', venues_replace)

# Commit and close
conn.commit()
conn.close()

print("All venue records inserted or updated successfully.")
