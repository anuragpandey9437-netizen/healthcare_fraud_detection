from faker import Faker
import os

fake = Faker()

OUTPUT = "data_generator/output"
os.makedirs(OUTPUT, exist_ok=True)

NUM_PATIENTS = 5000
NUM_HOSPITALS = 200
NUM_DOCTORS = 1000
NUM_CLAIMS = 20000
NUM_HISTORY = 15000