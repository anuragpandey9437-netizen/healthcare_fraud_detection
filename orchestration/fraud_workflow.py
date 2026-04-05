# from agents.medical_agent import medical_check
# from agents.patient_agent import patient_risk
# from agents.hospital_agent import hospital_risk
# from agents.policy_agent import policy_check
# from agents.fraud_scoring_agent import combine_scores

# def run_pipeline(claim):

#     results = []

#     medical = medical_check(claim)
#     results.append(medical)

#     patient = patient_risk(claim["patient_id"])
#     results.append(patient)

#     hospital = hospital_risk(claim["hospital"])
#     results.append(hospital)

#     policy = policy_check(claim["policy_id"])
#     results.append(policy)

#     final = combine_scores(results)

#     return final