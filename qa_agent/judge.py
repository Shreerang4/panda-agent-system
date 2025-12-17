from datetime import datetime
from db import providers_col, qa_results_col
from qa_agent.comparators import compare_field

def run_qa_for_validation_result(val_result, run_id):
    """
    Input: A document from 'validation_results' collection.
    Action: Fetch original provider data -> Compare -> Score.
    Output: A document for 'qa_results'.
    """
    doctor_id = val_result.get("doctor_id")
    task_id = val_result.get("task_id")
    evidence_list = val_result.get("evidence", [])
    
    # 1. Fetch Golden Record (The "Original Data")
    original_record = providers_col.find_one({"doctor_id": doctor_id})
    if not original_record:
        return {"error": f"Provider {doctor_id} missing in DB"}

    field_analysis = {}
    total_confidence = 0
    field_count = 0
    mismatches = []

    # 2. Group Evidence by Field
    # We want to see if ANY source matches the original data
    evidence_by_field = {}
    for item in evidence_list:
        f = item["field"]
        if f not in evidence_by_field: evidence_by_field[f] = []
        evidence_by_field[f].append(item)

    # 3. Compare Logic
    for field, items in evidence_by_field.items():
        field_count += 1
        original_val = original_record.get(field, "N/A")
        
        # Find the BEST match among all sources for this field
        best_status = "MISMATCH"
        best_score = 0
        best_evidence_val = None
        source_breakdown = []

        for item in items:
            source_val = item.get("candidate_value")
            status, score, msg = compare_field(field, original_val, source_val)
            
            source_breakdown.append({
                "source": item["source"],
                "value": source_val,
                "status": status,
                "score": score
            })

            # Optimistic QA: If one source matches, we trust it
            if score > best_score:
                best_score = score
                best_status = status
                best_evidence_val = source_val

        # 4. Log Mismatches (if even the best source failed)
        if best_status == "MISMATCH":
            mismatches.append({
                "field": field,
                "original": original_val,
                "best_candidate": best_evidence_val
            })

        field_analysis[field] = {
            "original_value": original_val,
            "final_status": best_status,
            "confidence_score": best_score,
            "details": source_breakdown
        }
        total_confidence += best_score

    # 5. Calculate Final Verdict
    avg_confidence = total_confidence / field_count if field_count > 0 else 0
    
    final_verdict = "VERIFIED"
    if avg_confidence < 70 or len(mismatches) > 0:
        final_verdict = "FLAGGED"

    # 6. Construct QA Result
    qa_doc = {
        "run_id": run_id,
        "qa_id": f"QA-{task_id}",
        "related_task_id": task_id,
        "doctor_id": doctor_id,
        "doctor_name": original_record.get("name"),
        "timestamp": datetime.utcnow(),
        "overall_confidence_score": round(avg_confidence, 2),
        "final_verdict": final_verdict,
        "mismatch_count": len(mismatches),
        "field_analysis": field_analysis
    }

    # 7. Save to MongoDB
    qa_results_col.insert_one(qa_doc)
    
    return qa_doc