from dataset_generator.generators.patient_generator import generate_patients
from dataset_generator.generators.hospital_generator import generate_hospitals
from dataset_generator.generators.doctor_generator import generate_doctors
from dataset_generator.generators.history_generator import generate_patient_history
from dataset_generator.generators.claim_generator import generate_claims


if __name__ == "__main__":

    print("Generating patients...")
    generate_patients()

    print("Generating hospitals...")
    generate_hospitals()

    print("Generating doctors...")
    generate_doctors()

    print("Generating patient history...")
    generate_patient_history()

    print("Generating claims...")
    generate_claims()

    print("Data generation completed.")