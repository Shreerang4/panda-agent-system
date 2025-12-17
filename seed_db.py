from datetime import datetime, timedelta
from db import providers_col, priority_queue_col, validation_results_col, qa_results_col

def seed():
    print("🧹 Cleaning Database...")
    for col in [providers_col, priority_queue_col, validation_results_col, qa_results_col]:
        col.delete_many({})

    # Dates
    stale_date = datetime.utcnow() - timedelta(days=600) # Urgent
    recent_date = datetime.utcnow() - timedelta(days=5)  # Safe

    providers = [
        # === GROUP 1: VERIFY NOW (Critical + Stale) ===
        # SCENARIO 1: Rajesh (Needs Update)
        {"npi_id": "AP001", "name": "Rajesh Kumar", "critical_role": True, "last_verified_at": stale_date, "practice_phone": "000-000-0000"},
        # SCENARIO 2: Anjali (Confirmation)
        {"npi_id": "FT002", "name": "Anjali Mehta", "critical_role": True, "last_verified_at": stale_date, "practice_phone": "+91-22-6799-4444"},
        # SCENARIO 3: Vikram (Conflict)
        {"npi_id": "VK004", "name": "Vikram Singh", "critical_role": True, "last_verified_at": stale_date, "practice_phone": "OLD-NUM-888"},

        # === GROUP 2: PRIORITY QUEUE (Not Critical + Recent) ===
        {"npi_id": "AI003", "name": "Suresh Verma", "critical_role": False, "last_verified_at": recent_date, "practice_phone": "+91-11-2658-8500"},
        {"npi_id": "PR005", "name": "Priya Reddy",  "critical_role": False, "last_verified_at": recent_date, "practice_phone": "+91-40-2360-7777"},
        {"npi_id": "AM006", "name": "Amit Mitra",   "critical_role": False, "last_verified_at": recent_date, "practice_phone": "+91-33-2222-8888"}
    ]
    providers_col.insert_many(providers)
    print("✅ Seed Complete: 3 Critical (Verify Now) + 3 Standard (Queue).")

if __name__ == "__main__":
    seed()