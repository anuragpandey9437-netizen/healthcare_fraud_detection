import csv

from dataset_generator.config import NUM_HOSPITALS,fake,OUTPUT


def generate_hospitals():

    hospitals = []

    for i in range(1, NUM_HOSPITALS + 1):

        hospitals.append({
            "hospital_id": i,
            "name": fake.company(),
            "city": fake.city()
        })

    with open(f"{OUTPUT}/hospitals.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=hospitals[0].keys())
        writer.writeheader()
        writer.writerows(hospitals)

    return hospitals