from datetime import datetime
from db import providers_col, validation_results_col
from validation.sources.hospital_directory import HospitalDirectorySource
from validation.sources.third_party import ThirdPartySource

# Initialize Sources
sources = [HospitalDirectorySource(), ThirdPartySource()]

def run_validation_for_task(task, run_id):
    """
    Takes a Task -> Scrapes Sources -> Saves Evidence to DB
    """
    doctor_id = task.get("doctor_id")
    # For MVP, we assume hospital_id=101 if missing, or fetch from task
    hospital_id = task.get("hospital_id", 101) 
    
    # 1. Get Doctor Name (to search in HTML)
    doc_record = providers_col.find_one({"doctor_id": doctor_id})
    if not doc_record:
        return {"error": "Doctor not found in DB"}

    evidence_bundle = []
    
    # 2. Query Each Source
    for src in sources:
        result = src.fetch_evidence(hospital_id, doc_record["name"])
        
        # Handle Source Errors (e.g., site down)
        if "error" in result:
            evidence_bundle.append({
                "source": src.source_name,
                "status": "ERROR",
                "error": result["error"]
            })
            continue

        data = result["data"]
        url = result.get("url")

        # 3. Extract specific fields requested by Master Agent
        requested_fields = task.get("verify_fields", ["practice_phone", "opd_timings"])
        
        for field in requested_fields:
            scraped_val = data.get(field)
            
            entry = {
                "source": src.source_name,
                "field": field,
                "url": url,
                "extracted_at": datetime.utcnow().isoformat(),
                "candidate_value": scraped_val,
                "field_missing": scraped_val is None
            }
            evidence_bundle.append(entry)

    # 4. Save to MongoDB (validation_results)
    validation_doc = {
        "run_id": run_id,
        "task_id": task.get("task_id", "UNKNOWN"),
        "hospital_id": hospital_id,
        "doctor_id": doctor_id,
        "validated_at": datetime.utcnow(),
        "status": "SUCCESS" if evidence_bundle else "FAILED",
        "evidence": evidence_bundle
    }

    validation_results_col.update_one(
        {"task_id": task.get("task_id"), "run_id": run_id},
        {"$set": validation_doc},
        upsert=True
    )

    return validation_doc