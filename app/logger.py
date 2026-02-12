import csv
import os
from datetime import datetime

def save_data_to_csv(filename, data_dict):
    ''' Saves measurement data into a CSV file '''
    # create folder if needed
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    # build header according to set measurements
    headers = list(data_dict.keys())

    # Transpose dict values so we can write row-wise
    rows = zip(*[data_dict[key] for key in headers])

    # Open file and write
    with open(filename, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    return