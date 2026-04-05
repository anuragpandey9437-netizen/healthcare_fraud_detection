import json
import random

from dataset_generator.config import NUM_CLAIMS, OUTPUT, fake
from dataset_generator.schemas import disease_treatment_map, all_diseases, all_treatments


def generate_claim():

    diagnosis = random.choice(all_diseases)

    if random.random() < 0.7:
        treatment = random.choice(disease_treatment_map[diagnosis])
    else:
        treatment = random.choice(all_treatments)

    return {
        "claim_id": fake.uuid4(),
        "patient_id": random.randint(1, 5000),
        "policy_id": random.randint(1, 2000),
        "diagnosis": diagnosis,
        "treatment": treatment,
        "claim_amount": random.randint(20000, 500000)
    }

def generate_claims():

    claims = []

    for _ in range(NUM_CLAIMS):
        claims.append(generate_claim())

    with open(f"{OUTPUT}/claims.json", "w") as f:
        json.dump(claims, f, indent=2)