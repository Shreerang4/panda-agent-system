from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["panda_db"]

providers_col = db["providers"]             # Baseline (Local DB)
hospitals_col = db["hospitals"]
departments_col = db["departments"]
priority_queue_col = db["priority_queue"]
validation_results_col = db["validation_results"] # Evidence Storage
qa_results_col = db["qa_results"]           # Final Detailed Report