from orchestration.fraud_graph import build_fraud_graph


if __name__ == "__main__":

    claim = {
        "patient_id": "P001",
        "hospital": "CityCare Hospital",
        "diagnosis": "Migraine",
        "procedure": "MRI Scan",
        "cost": 45000
    }

    app = build_fraud_graph()

    result = app.invoke({
        "claim": claim
    })

    print("\n====== FRAUD INVESTIGATION RESULT ======\n")
    print(result["final_decision"])