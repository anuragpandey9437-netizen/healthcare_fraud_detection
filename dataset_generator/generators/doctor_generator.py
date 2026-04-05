import csv
import random

from dataset_generator.config import NUM_DOCTORS, fake, OUTPUT

def generate_doctors():

    doctors = []

    specializations = [
        "cardiology",
        "orthopedic",
        "general medicine",
        "neurology"
    ]

    for i in range(1, NUM_DOCTORS + 1):

        doctors.append({
            "doctor_id": i,
            "name": fake.name(),
            "specialization": random.choice(specializations)
        })

    with open(f"{OUTPUT}/doctors.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=doctors[0].keys())
        writer.writeheader()
        writer.writerows(doctors)

    return doctors