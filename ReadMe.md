# NFL JSON Cleaning and Backend DB Methodology

## 1. Initial JSON Exploration
- Opened the JSON to find a key variable to split the data into workable chunks.
- Initially thought **`Date`** might be the best option.
- Discovered **32 records per week**:
  - 16 for simple matchup data.
  - 16 for detailed game info.

## 2. Choosing the Right Anchor Field
- Extract `Year` and `Week`.
- Tried using `matchup.shortName` (e.g., `"Team A @ Team B"`) to split into home/away teams.
- Found that the **`competitions`** and **`competitors`** list is the better anchor:
  - **`competitions`** Appears 16 times per week. (Less if Bye)
  - **`competitors`** Appears 2 times per **`competitions`**.
- Once I saw this the parsing became fairly straightforward

## 3. Decide on ID Fields
- Team ID assigns UID based on team
- Venue ID based on stadium
- Game ID based on competition
    - All Game IDs unique
- Decided to store them all for future join possibilities

## 4. Stat Leaders and Categories
- `leaders` list contains all stat category values.
- Iterate over each stat and athlete:
  - Append results to a list.
  - Categories include **passingYards**, **rushingYards**, **receivingYards**, identified by `statName`.
  - Should I break this up by comp, yds, tds, ints, etc.?
  - Store player profile links/headshots/playerIDs, etc
    - Decided against it for this exercise

## 5. Data Irregularities
- Some weeks return `None` for stat leaders, scores, etc., due to different JSON structures.
- `linescores` dictionary disappears entirely starting in 2025:
  - Coincides with betting data being added.
  - 2025 games are not played yet.
- Problem weeks:
  - **2017 Week 1 (MIA vs. TB)** — postponed due to Hurricane Irma, moved to Week 11.
  - **2022 Week 17 (CIN vs. BUF)** — cancelled due to Damar Hamlin incident.

## 6. Game Status
- Store `status` to flag postponed/cancelled games.

## 7. Special Game Locations
- `neutralSite` boolean indicates neutral-location games (e.g., Madrid, São Paulo).
- Store `neutralSite` and location:
  - Frontend can label as `NFL {City} Game` (similar to ESPN).
- Store **stadiums** and **teams** as IDs for cleaner querying.
- Example: 2022 Bills vs. Browns played in Detroit due to relocation.

## 8. Historical Data Considerations
- Handle relocations and name changes:
  - LAC → Los Angeles, Oakland → Vegas, Washington Redskins → Commanders.
  - Build `team_dict` starting in 2024 when names are stable.
  - Team IDs remain consistent across seasons (verified back to 2015).

## 9. Time Zone Handling
- Convert game times to local time.
- Account for daylight savings changes.
- Manually created a flat file for import into db for use in timezone calculations
- If you don't do this the dates are incorrect for TNF, SNF, MNF

## 10. Compile a table showing Team/Opponent/score for organizational purposes
- Create it with game IDs to join for venues, stats, etc.
- Bye week handling:
  - Build a team dictionary to verify all teams are present.
  - Loop over year, team - find if a week 4-14 is missing. If so, make a bye week record with null/none as other fields
  - If missing, create a bye week record.

## 11. Extra Data to Store
- Store game headlines?
- Maybe that's just an ESPN thing. Not best for internal scoreboard development
