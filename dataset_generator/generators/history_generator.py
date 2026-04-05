import csv
import random
from dataset_generator.config import  fake, OUTPUT,NUM_HISTORY, NUM_PATIENTS
from dataset_generator.schemas import all_diseases


def generate_patient_history():

    history = []

    for _ in range(NUM_HISTORY):

        history.append({
            "patient_id": random.randint(1, NUM_PATIENTS),
            "diagnosis": random.choice(all_diseases),
            "date": fake.date_between(start_date="-3y", end_date="today")
        })

    with open(f"{OUTPUT}/patient_history.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=history[0].keys())
        writer.writeheader()
        writer.writerows(history)