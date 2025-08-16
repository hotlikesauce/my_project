import os, time, json, logging
import pandas as pd
import sqlite3
from zoneinfo import ZoneInfo


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', filename='logs//etl.log',  )

def main():
    # Get the directory where your script file lives
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Construct the path to the 'data' folder inside the same directory as the script
    data_folder = os.path.join(script_dir, "data")

    all_games = []
    team_id_list = []

    for file in os.listdir(data_folder):
        file_path = os.path.join(data_folder, file)
        data = load_and_flatten_json(file_path)
        gameweek = get_week(data)
        events = data.get('events', [])
        for event in events:
            competitions = event.get('competitions', [])
            game_info = parse_competitions(competitions, gameweek)
            # Extend instead of append to make a list full of dicts - flatten it for use in pandas
            all_games.extend(game_info)
             # Build Team Dict with IDs if it's week 1, since all teams play you can get a comprehensive list
            # We're going to do this in 2024 to handle LAC/LA Change and WAS Team Name Change
            if gameweek['year']==2024 and gameweek['week']==1:
                buid_team_dict(competitions,team_id_list)

    
    # Time to push to SQL/or a NoSQL solution
    df_games = pd.DataFrame(all_games)

    # Convert UTC to Local time for use in scoreboard frontend
    # Manually inserted a table of venueIDs for join purposes and calculations
    df_games = get_local_timezones(df_games)

    df_games['home_team_id'] = pd.to_numeric(df_games['home_team_id'])
    df_games['away_team_id'] = pd.to_numeric(df_games['away_team_id'])
    load_sql(df_games,'game_data')
    


    df_teams = pd.DataFrame(team_id_list)
    df_teams['team_id'] = pd.to_numeric(df_teams['team_id'])
    load_sql(df_teams, 'team_ids')            

    # Build results by team(all_games)    
    results_by_team = build_team_tables(df_games)
    load_sql(results_by_team, "results_by_team")



def load_and_flatten_json(file):
    try:
        with open(file) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
                logging.warning(f"Failed to parse {file}: {e}")  
    
    return data

def get_week(obj):
    season = obj.get("season", {})
    season_year = season.get("year")
    week = obj.get("week", {})
    season_week = week.get("number")
    gameweek = {"year": season_year,
                "week": season_week}
    
    return (gameweek)

def parse_competitions(competitions,week):
    # Parse the competitions and competitors for each game
    results = []

    try:
        for comp in competitions:
            # Basic game info
            game_id = comp.get("id")
            
            # split out date and time fields, time is in UTC
            date_str = comp.get("date")

            # Game Status for postponements, cancellations, and scheduled games
            status = comp.get("status",{}).get("type").get("name")

            # Check for neutral site games to determine international games
            neutral_site = comp.get("neutralSite")

            # Venue info (may be missing)
            venue = comp.get("venue", {})
            venue_id = venue.get("id", {})
            venue_name = venue.get("fullName")
            venue_city = venue.get("address", {}).get("city")
            venue_state = venue.get("address", {}).get("state")
            venue_country = venue.get("address", {}).get("country")
            
            
            # Store teams info keyed by home/away
            # Home and away teams are stored as prefix home or away_
            teams_info = {}
            for competitor in comp.get("competitors", []):
                prefix = competitor.get("homeAway", "").lower() + "_"  # "home_" or "away_"
                team = competitor.get("team", {})
                teams_info[prefix + "team_id"] = team.get("id")
                teams_info[prefix + "team_name"] = team.get("displayName")
                teams_info[prefix + "team_location"] = team.get("location")
                teams_info[prefix + "team_abbr"] = team.get("abbreviation")
                teams_info[prefix + "team_score"] = competitor.get("score")
                teams_info[prefix + "winner"] = competitor.get("winner")
                
                
                # Quarter Scores are stored as dicts in linescores
                linescores = competitor.get("linescores", [])
                quarters = {1: "1Q", 2: "2Q", 3: "3Q", 4: "4Q", 5: "OT"}

                # Initialize all to None first
                for q in quarters.values():
                    teams_info[f"{prefix}{q}"] = None

                # Fill values based on period
                for score in linescores:
                    period = score.get("period")
                    if period in quarters:
                        teams_info[f"{prefix}{quarters[period]}"] = score.get("value")


                

                running_record = competitor.get("records", [])
                teams_info[prefix + "running_record"] = running_record[0]["summary"]

                
            # Fill in matchup data. Outside of competitor loop to allow both to populate
            teams_info['matchup'] = teams_info['home_team_name'] + " @ " + teams_info['away_team_name']
            teams_info['matchup_abbr'] = teams_info['home_team_abbr'] + " @ " + teams_info['away_team_abbr']

            
            # Parse Stat Leaders into a flat list
            leaders_list = []
            for stat_category in comp.get("leaders", []):
                stat_name = stat_category.get('name')
                display_name = stat_category.get('displayName')
                abbreviation = stat_category.get('abbreviation')
                
                for athlete_entry in stat_category.get('leaders', []):
                    athlete_name = athlete_entry['athlete']['fullName']
                    display_value = athlete_entry.get('displayValue')
                    
                    leaders_list.append({
                    "stat_name": stat_name,
                    "display_name": display_name,
                    "abbreviation": abbreviation,
                    "athlete_name": athlete_name,
                    "display_value": display_value
                    })

            passing = next((l for l in leaders_list if l["stat_name"] == "passingYards"), {})
            rushing = next((l for l in leaders_list if l["stat_name"] == "rushingYards"), {})
            receiving = next((l for l in leaders_list if l["stat_name"] == "receivingYards"), {})

                    
            results.append({
                # ** to unpack value key pairs
                # Get week and year from getWeek function
                **week,
                "game_id": game_id,
                "date_utc": date_str,
                "game_status": status,
                # Teams info with prefixes
                **teams_info,
                
                # Venue Info
                "venue_id": venue_id,
                "venue_name": venue_name,
                "venue_city": venue_city,
                "venue_state": venue_state,
                "venue_country": venue_country,
                "neutral_site": neutral_site,
                
                # Leaders info (assumes order: passing, rushing, receiving)
                "passing_leader": passing.get("athlete_name"),
                "passing_statline": passing.get("display_value"),
                "rushing_leader": rushing.get("athlete_name"),
                "rushing_statline": rushing.get("display_value"),
                "receiving_leader": receiving.get("athlete_name"),
                "receiving_statline": receiving.get("display_value")
            })

        

        return results

    except Exception as e:
            logging.error(f"An unexpected error occurred: {e}")

def buid_team_dict(competitions, team_id_list):
    # Also pass Team and ID into team_dict functions to check for bye weeks
    # Also want to assign team_ids to look for city, name changes
    for comp in competitions:
        for competitor in comp.get("competitors", []):
            team = competitor.get('team', {})
            # venue = comp.get("venue", {})

            new_entry = {
                "team_id": team.get('id'),
                "team_abbr": team.get('abbreviation'),
                "team_name": team.get('displayName'),
            }

            # Check if this exact team (id, name, abbr) already exists
            exists = any(
                d["team_id"] == new_entry["team_id"] and
                d["team_name"] == new_entry["team_name"] and
                d["team_abbr"] == new_entry["team_abbr"]
                for d in team_id_list
            )
            if not exists:
                team_id_list.append(new_entry)

def get_local_timezones(df):
    conn = sqlite3.connect('data.db')
    df_venues = pd.read_sql("select venue_id, timezone from venue_ids", conn)
    df['venue_id'] = df['venue_id'].astype(int)
    df = df.merge(df_venues, on="venue_id", how="left")
    # Check which rows have missing timezones
    #missing_tz = df[df['timezone'].isna()]
    #if missing_tz.empty:
        #print(missing_tz[['venue_id', 'venue_name', 'timezone']])


    # Make sure your UTC column is parsed as timezone-aware
    df['date_utc'] = pd.to_datetime(df['date_utc'], utc=True)

    # Function to convert per-row
    def convert_to_local(row):
        return row['date_utc'].astimezone(ZoneInfo(row['timezone']))


    # create string columns for day-of-week, date, and time (HH:MM)
    df['day_of_week'] = df.apply(convert_to_local, axis=1).apply(lambda x: x.strftime('%A'))
    df['date_local'] = df.apply(convert_to_local, axis=1).apply(lambda x: x.strftime('%Y-%m-%d'))
    df['time_local'] = df.apply(convert_to_local, axis=1).apply(lambda x: x.strftime('%H:%M'))
    

        
    return df
    conn.close()

def build_team_tables(df_games):
    team_rows = []
    #bye weeks are only 4-14
    bye_weeks = range(4, 15)  


    for _, row in df_games.iterrows():
        # Home team row
        team_rows.append({
            "team_id": row["home_team_id"],
            "venue_id": row["venue_id"],
            "game_id": row["game_id"],
            "game_status": row["game_status"],
            "team": row["home_team_name"],
            "team_abbr": row["home_team_abbr"],
            "opponent": row["away_team_name"],
            "team_score": int(row["home_team_score"]),
            "opponent_score": int(row["away_team_score"]),
            # Handle Postponed/Suspended
            "W_L": (
                "P/S" if row["game_status"] not in ["STATUS_FINAL", "STATUS_SCHEDULED"]
                else (
                    None if row["game_status"] == "STATUS_SCHEDULED"
                    else (
                        "W" if int(row["home_team_score"]) > int(row["away_team_score"])
                        else ("L" if int(row["home_team_score"]) < int(row["away_team_score"]) else "T")
                    )
                )
            ),
            # Suspended games make running record a mess, ESPN Has Errors/Inaccuracies in their 2022 JSON for BUF/CIN
            "running_record": ("0-0" if row["week"] == 1 and row["game_status"] != "STATUS_FINAL" else row["home_running_record"]),
            "year": row["year"],
            "week": row["week"],
            "date_local": row["date_local"],
            "time_local": row["time_local"]
        })
        
        # Away team row
        # builds team/opponent based on away and home for organizational purposes.
        team_rows.append({
            "team_id": row["away_team_id"],
            "venue_id": row["venue_id"],
            "game_id": row["game_id"],
            "game_status": row["game_status"],
            "team": row["away_team_name"],
            "team_abbr": row["away_team_abbr"],
            "opponent": row["home_team_name"],
            "team_score": int(row["away_team_score"]),
            "opponent_score": int(row["home_team_score"]),
            # Handle Postponed/Suspended
            "W_L": (
                "P/S" if row["game_status"] not in ["STATUS_FINAL", "STATUS_SCHEDULED"]
                else (
                    None if row["game_status"] == "STATUS_SCHEDULED"
                    else (
                        "W" if int(row["away_team_score"]) > int(row["home_team_score"])
                    else ("L" if int(row["away_team_score"]) < int(row["home_team_score"]) else "T")
                    )
                )
            ),

            # Suspended games make running record a mess, ESPN Has Errors/Inaccuracies in their 2022 JSON for BUF/CIN
            "running_record": ("0-0" if row["week"] == 1 and row["game_status"] != "STATUS_FINAL" else row["away_running_record"]),
            "year": row["year"],
            "week": row["week"],
            "date_local": row["date_local"],
            "time_local": row["time_local"]
        })

    # Find bye weeks
    # Existing weeks for this team
    df_teams = pd.DataFrame(team_rows)

    # ---- Fill missing weeks with BYE ----
    final_rows = []

    for year in df_teams["year"].unique():
        for team_name in df_teams[df_teams["year"] == year]["team"].unique():
            # Filter by both team and year
            team_df = df_teams[(df_teams["team"] == team_name) & (df_teams["year"] == year)].copy()
            
            existing_weeks = set(team_df["week"])
            
            # Determine the full week range for this team/year
            all_weeks = range(team_df["week"].min(), team_df["week"].max() + 1)
            missing_weeks = [w for w in bye_weeks if w not in existing_weeks]

            # Keep existing rows
            final_rows.append(team_df)
            
            # Add BYE weeks
            missing_weeks = [w for w in all_weeks if w not in existing_weeks]
            for w in missing_weeks:
                final_rows.append(pd.DataFrame([{
                    "team_id": team_df["team_id"].iloc[0],
                    "venue_id": None,
                    "game_id": None,
                    "team": team_df["team"].iloc[0],
                    "opponent": "BYE",
                    "team_score": None,
                    "opponent_score": None,
                    "W_L": None,
                    "running_record": None,
                    "year": year,
                    "week": w,
                    "date_local": None,
                    "time_local": None
                }]))

    # Combine & sort
    df_teams_complete = pd.concat(final_rows, ignore_index=True)
    df_teams_complete = df_teams_complete.sort_values(["team", "week"]).reset_index(drop=True)

    return df_teams_complete

def load_sql(df,table):
    conn = sqlite3.connect('data.db')
    df.to_sql(table, conn, if_exists='replace', index=False)
    logging.info(f"Added {table} with {len(df)} records to data.db")
    conn.close()




if __name__ == '__main__':
    logging.info("---Beginning ESPN Game ETL---")
    start_time = time.time()
    main()
    end_time = time.time()
    elapsed_time = end_time - start_time
    print(f"Elapsed time: {elapsed_time:.2f} seconds")
    logging.info(f"Elapsed time: {elapsed_time:.2f} seconds")
    logging.info(f"---End ESPN Game ETL---")


