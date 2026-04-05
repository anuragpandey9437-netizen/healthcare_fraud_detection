import csv
import random
from dataset_generator.config import NUM_PATIENTS
from dataset_generator.config import fake,OUTPUT

def generate_patients():

    patients = []

    for i in range(1, NUM_PATIENTS + 1):

        patients.append({
            "patient_id": i,
            "name": fake.name(),
            "age": random.randint(18, 85),
            "city": fake.city()
        })

    with open(f"{OUTPUT}/patients.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=patients[0].keys())
        writer.writeheader()
        writer.writerows(patients)

    return patients