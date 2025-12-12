from collections import defaultdict
from datetime import datetime, timezone, timedelta, date
import json
import os, sys, time
from pathlib import Path
import re
import gzip
import glob
import csv
from statistics import mean

RAW_LOCATION = "./raw"
OUT_LOCATION = "./"

def timezone_adjust(dt:datetime):
    # Bug in Solis data, exporting winter dates with BST time added
    winter_time = datetime(year=2022, month=3, day=27, hour=1)
    
    if dt < winter_time:
        return dt - timedelta(days=0, seconds=0, microseconds=0, milliseconds=0, minutes=0, hours=1, weeks=0)

    return dt

def kw_to_kwh(kw_value:float, start_time:datetime, end_time:datetime):
    return kw_value * ((end_time - start_time).total_seconds() / 3600)

def placeholder_files():
    file_paths = glob.glob(os.path.join(RAW_LOCATION, '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].json*'))

    # If there aren't any existing files
    if len(file_paths) == 0:
        file_paths = [(date.today() - timedelta(days=1)).strftime("%Y-%m-%d")]
    
    file_paths.sort()
    last_file = file_paths[-1]
    
    date_range = {
        'start': datetime.strptime(last_file.replace(os.path.join(RAW_LOCATION) + '/', '', 1)[0:10], "%Y-%m-%d")  + timedelta(days=1), # Start at the "next" day
        'end': datetime.today()
    }

    print('')

    print("Enter range to generate files or leave as default, which will be \033[96m%s\033[0m to \033[96m%s\033[0m" % (date_range['start'].strftime("%Y-%m-%d"), date_range['end'].strftime("%Y-%m-%d")))
    given_range = input(" [Enter] for default, or in the format of \033[96mYYYY-MM-DD YYYY-MM-DD\033[0m: ")

    if given_range != '':
        date_range = {
            'start': datetime.strptime(re.search(r'^\d{4}-\d{2}-\d{2}', given_range).group(0), "%Y-%m-%d"),
            'end': datetime.strptime(re.search(r'\d{4}-\d{2}-\d{2}$', given_range).group(0), "%Y-%m-%d")
        }
    
    print("Using range: \033[96m%s\033[0m to \033[96m%s\033[0m" % (date_range['start'].strftime("%Y-%m-%d"), date_range['end'].strftime("%Y-%m-%d")))

    date_list = [date_range['start'] + timedelta(days=x) for x in range(0, (date_range['end'] - date_range['start']).days)]

    for d in date_list:
        Path(os.path.join(RAW_LOCATION, "%s.json" % d.strftime("%Y-%m-%d"))).touch(exist_ok = True)

    print("%d files written" % len(date_list))

def aggregate():
    correct_files = False

    while correct_files is False:
        file_glob = input(" Enter file glob (regex like syntax allowed e.g. 2024-0[1,2,3]*.json.gz): ")

        file_paths = glob.glob(os.path.join(RAW_LOCATION, file_glob))
        file_paths.sort()
        
        print('')
        print(len(file_paths), "files found")
        
        if len(file_paths) > 0:
            print("\tFirst file: ", file_paths[0])
            print("\tLast file: ", file_paths[-1])
            print('')

            correct_files = (input(" Are these correct (Y or any other key to try searching again): ") == 'Y')
        
        print('')

    local_timezone: datetime = datetime.now(timezone.utc).astimezone()

    COLUMNS = ["Timestamp", "Month", "Date", "Hour", "Hour of day", "Week", "Weekday", "Month name", "Year", "Using (kWh)", "Generating (kWh)", "Power from Grid (kWh)", "Power to Grid (kWh)", "Battery charging (kWh)", "Battery discharge (kWh)","Battery %"]

    out_file = ""

    aggregated_results = {}

    for file_path in file_paths:
        with gzip.open(file_path, "r") as file_contents:
            json_contents = json.load(file_contents)
            
            # Set a starting duration, so that we can calculate kWh
            kwh_start = datetime.strptime(json_contents[0]["time"], "%Y-%m-%d %H:%M:%S")
            kwh_start = timezone_adjust(kwh_start.replace(hour=0, minute=0, second=0))

            if out_file != os.path.basename(file_path)[0:7]:
                out_file = os.path.basename(file_path)[0:7]
            
            header = False

            if not os.path.exists(os.path.join(OUT_LOCATION, "%s.csv" % out_file)):
                header = True

            # with open(os.path.join(OUT_LOCATION, "%s.csv" % out_file), mode="a", newline='') as csvfile:
            #     csvwriter = csv.writer(csvfile, quoting=csv.QUOTE_MINIMAL)

                # if header:
                #     csvwriter.writerow(COLUMNS)

                for data_result in json_contents:
                    output = []
                    
                    timestamp = timezone_adjust(datetime.strptime(data_result["time"], "%Y-%m-%d %H:%M:%S"))
                

                    if timestamp.strftime("%Y-%m-%d %H") not in aggregated_results:
                        aggregated_results[timestamp.strftime("%Y-%m-%d %H")] = {
                            "Month": timestamp.strftime("%Y-%m"),
                            "Date": timestamp.strftime("%Y-%m-%d"),
                            "Hour": timestamp.strftime("%Y-%m-%d %H"),
                            "Hour of day": timestamp.strftime("%H"),
                            "Week": datetime.strptime(timestamp.strftime("%Y %W 1"), "%Y %W %w").strftime("%Y-%m-%d"),
                            "Weekday": timestamp.strftime("%A"),
                            "Month name": timestamp.strftime("(%m) %B"),
                            "Year": timestamp.strftime("%Y"),
                            "Number events": 0,
                            "Using (kWh)": 0,
                            "Generating (kWh)": 0,
                            "Power from Grid (kWh)": 0,
                            "Power to Grid (kWh)": 0,
                            "Battery charging (kWh)": 0,
                            "Battery discharge (kWh)": 0,
                            "Battery %": []
                        }

                    # Dates
                    # output.append(timestamp.strftime("%Y-%m-%d %H:%M:%S"))
                    # output.append(timestamp.strftime("%Y-%m"))
                    # output.append(timestamp.strftime("%Y-%m-%d"))
                    # output.append(timestamp.strftime("%Y-%m-%d %H"))
                    # output.append(timestamp.strftime("%H"))

                    # Record counter
                    aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Number events"] += 1

                    # Power
                    # output.append(data_result["familyLoadPower"]/1000) # Using
                    aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Using (kWh)"] += kw_to_kwh(data_result["familyLoadPower"]/1000, kwh_start, timestamp)
                    # output.append(data_result["pac"]/1000) # Generating
                    aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Generating (kWh)"] += kw_to_kwh(data_result["pac"]/1000, kwh_start, timestamp)
                    if data_result["pSum"] < 0:
                        # output.append(data_result["pSum"]*-1/1000) # Power from grid
                        aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Power from Grid (kWh)"] += kw_to_kwh(data_result["pSum"]*-1/1000, kwh_start, timestamp)
                        # output.append(0)
                    else:
                        # output.append(0)
                        # output.append(data_result["pSum"]/1000) # Power to grid
                        aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Power to Grid (kWh)"] += kw_to_kwh(data_result["pSum"]/1000, kwh_start, timestamp)

                    # Battery
                    if data_result["batteryPower"] < 0:
                        # output.append(0)
                        # output.append(data_result["batteryPower"]*-1/1000) # Battery discharge
                        aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Battery discharge (kWh)"] += kw_to_kwh(data_result["batteryPower"]*-1/1000, kwh_start, timestamp)
                    else:
                        # output.append(data_result["batteryPower"]/1000) # Battery charging
                        aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Battery charging (kWh)"] += kw_to_kwh(data_result["batteryPower"]/1000, kwh_start, timestamp)
                        # output.append(0)
                    # output.append(data_result["batteryCapacitySoc"]/100) # Battery percentage
                    aggregated_results[timestamp.strftime("%Y-%m-%d %H")]["Battery %"].append(data_result["batteryCapacitySoc"]/100)

                    # Set kwh_start for next iteration
                    kwh_start = timestamp

                    # csvwriter.writerow(output)


    with open(os.path.join(OUT_LOCATION, "aggregated.csv"), mode="w", newline='') as csvfile:
        csvwriter = csv.writer(csvfile, quoting=csv.QUOTE_MINIMAL)

        csvwriter.writerow(["Number events"] + COLUMNS[1:])

        for result in aggregated_results.values():
            csvwriter.writerow([result["Number events"]] + list(map(lambda c: result[c], COLUMNS[1:-1])) + [mean(result["Battery %"])])

    print("Wrote %d records to %s" % (len(aggregated_results.values()), os.path.join(OUT_LOCATION, "aggregated.csv")))

def main():
    print('\033[93m' + "\nSolis data aggregator\n" + '\033[0m')

    os.makedirs(RAW_LOCATION, exist_ok=True)

    while True:
        print('Choose from the following functionality:')
        print(' \033[96m(1)\033[0m Create placeholder files to store down Solis inverter data.')
        print(' \033[96m(2)\033[0m Aggregate data into the final hourly aggregate.')
        print(' \033[96m(x)\033[0m Exit.')

        choice = input(" Enter \033[96m1\033[0m or \033[96m2\033[0m or \033[96mx\033[0m: ")

        if choice == 'x':
            return 0
        
        if choice == '1':
            placeholder_files()
        
        if choice == '2':
            aggregate()

        print('')
        time.sleep(1)

    return 'Unexpected exit'

if __name__ == '__main__':
    sys.exit(main())