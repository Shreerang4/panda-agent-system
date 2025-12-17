from flask import Flask, render_template_string, jsonify
import re
import requests
import uuid
from datetime import datetime
from db import providers_col, priority_queue_col, validation_results_col, qa_results_col

app = Flask(__name__)

# --- CONFIGURATION ---
WEIGHTS = {
    "PrimaryRegistry": 0.75,       
    "HospitalDirectory": 0.20,     
    "ThirdParty_Aggregator": 0.05  
}

def normalize(val):
    if not val: return None
    return re.sub(r'(\+91|0091)|[\s\-\(\)]', '', str(val).lower().strip())

# --- UI DASHBOARD ---
@app.route('/')
def index():
    # Sort: Critical tasks first
    v_now = list(priority_queue_col.find({"score": {"$gte": 0.8}}).sort("score", -1))
    p_queue = list(priority_queue_col.find({"score": {"$lt": 0.8}}).sort("score", -1))
    
    return render_template_string("""
        <div style="font-family: sans-serif; padding: 20px;">
            <h1>PANDA Dashboard</h1>
            <button onclick="fetch('/run_master_agent', {method:'POST'}).then(()=>location.reload())" 
                    style="padding:10px 20px; background:#007bff; color:white; border:none; border-radius:5px; cursor:pointer; margin-bottom:20px;">
                Run Master Agent Simulation
            </button>
            <div style="display:flex; gap:20px;">
                <div style="flex:1; border:1px solid #d9534f; border-radius:5px; overflow:hidden;">
                    <div style="background:#d9534f; color:white; padding:10px; font-weight:bold;">Verify Now ({{ v_now|length }})</div>
                    <div style="padding:10px; background:#fff5f5;">
                        {% for item in v_now %}
                            <div style="background:white; border:1px solid #ffcccc; margin-bottom:10px; padding:10px; border-left: 5px solid #d9534f;">
                                <strong>{{ item.npi_id }}</strong><br>
                                <span style="font-size:0.9em; color:#666;">Priority Score: {{ item.score }}</span><br>
                                {% if item.qa_status %}
                                    <div style="margin-top:5px; padding-top:5px; border-top:1px dashed #ccc;">
                                        <span style="font-weight:bold; color:blue;">🔍 Result: {{ item.qa_status }}</span><br>
                                        <span style="font-size:0.9em; color:green;">✅ Conf: {{ item.confidence_score }}</span><br>
                                        <span style="font-size:0.8em; color:#333; background:#e6e6e6; padding:2px 4px; border-radius:3px;">State: {{ item.status }}</span>
                                    </div>
                                {% else %}
                                    <span style="font-size:0.8em; color:#d9534f;">State: {{ item.status }}</span>
                                {% endif %}
                            </div>
                        {% endfor %}
                    </div>
                </div>
                <div style="flex:1; border:1px solid #0275d8; border-radius:5px; overflow:hidden;">
                    <div style="background:#0275d8; color:white; padding:10px; font-weight:bold;">Priority Queue ({{ p_queue|length }})</div>
                    <div style="padding:10px; background:#f0f8ff;">
                        {% for item in p_queue %}
                            <div style="background:white; border:1px solid #b3d7ff; margin-bottom:10px; padding:10px; border-left: 5px solid #0275d8;">
                                <strong>{{ item.npi_id }}</strong><br>
                                <span style="font-size:0.9em; color:#666;">Score: {{ item.score }}</span>
                            </div>
                        {% endfor %}
                    </div>
                </div>
            </div>
        </div>
    """, v_now=v_now, p_queue=p_queue)

# --- MASTER AGENT ---
@app.route('/run_master_agent', methods=['POST'])
def run_master_agent():
    master_run_id = f"M-RUN-{int(datetime.utcnow().timestamp())}"
    providers = list(providers_col.find())
    
    # CRITICAL: Clear old queue to prevent ID conflicts
    priority_queue_col.delete_many({}) 

    for p in providers:
        task_id = f"TASK-{p['npi_id']}-{uuid.uuid4().hex[:4].upper()}"
        days_stale = (datetime.utcnow() - p['last_verified_at']).days
        
        # Priority Logic: Critical + Stale (>365 days)
        if days_stale > 365 and p['critical_role']:
            score = 2.0
            status = "QUEUED_FOR_VALIDATION"
        else:
            score = 0.1
            status = "IDLE"
            task_id = "N/A"

        priority_queue_col.insert_one({
            "npi_id": p['npi_id'], 
            "score": score,
            "master_run_id": master_run_id,
            "current_task_id": task_id,
            "status": status,
            "qa_status": None,       # Explicitly null initially
            "confidence_score": None
        })
    return jsonify({"status": "Sorted into Verify Now vs Queue"})

# --- VALIDATION AGENT ---
@app.route('/run_validation_agent', methods=['POST'])
def run_validation():
    val_run_id = f"V-RUN-{int(datetime.utcnow().timestamp())}"
    # Fetch only tasks that are actually queued
    active_tasks = list(priority_queue_col.find({"status": "QUEUED_FOR_VALIDATION"}))
    evidence_batch = []
    
    for task in active_tasks:
        npi = task['npi_id']
        t_id = task['current_task_id']
        
        # Simulating Scraped Data
        if npi == "AP001": # Rajesh (Correct Data Found)
            evidence_batch.append({"npi_id": npi, "task_id": t_id, "val_run_id": val_run_id, "source": "HospitalDirectory", "value": "+91-44-2829-3333"}) 
            evidence_batch.append({"npi_id": npi, "task_id": t_id, "val_run_id": val_run_id, "source": "ThirdParty_Aggregator", "value": "000-000-0000"}) 
        elif npi == "FT002": # Anjali (Confirming Good Data)
            evidence_batch.append({"npi_id": npi, "task_id": t_id, "val_run_id": val_run_id, "source": "HospitalDirectory", "value": "+91-22-6799-4444"})
            evidence_batch.append({"npi_id": npi, "task_id": t_id, "val_run_id": val_run_id, "source": "ThirdParty_Aggregator", "value": "+91-22-6799-4444"})
        elif npi == "VK004": # Vikram (Conflict Found)
            evidence_batch.append({"npi_id": npi, "task_id": t_id, "val_run_id": val_run_id, "source": "HospitalDirectory", "value": "OLD-NUM-888"}) 
            evidence_batch.append({"npi_id": npi, "task_id": t_id, "val_run_id": val_run_id, "source": "ThirdParty_Aggregator", "value": "OLD-NUM-888"})

    if evidence_batch:
        validation_results_col.insert_many(evidence_batch)
        
    return jsonify({"validation_run_id": val_run_id, "evidence_collected": len(evidence_batch)})

# --- QA AGENT (ROBUST DB UPDATE) ---
@app.route('/run_qa_agent', methods=['POST'])
def run_qa():
    latest_val = validation_results_col.find_one(sort=[("_id", -1)])
    if not latest_val: return "No Evidence Found"
    current_val_run_id = latest_val['val_run_id']
    
    evidence_docs = list(validation_results_col.find({"val_run_id": current_val_run_id}, {"_id": 0}))
    # Get Unique Task IDs from the evidence batch
    task_ids = set(e['task_id'] for e in evidence_docs)
    
    report = f"\n=================================================================\n"
    report += f"   PANDA QA INTELLIGENCE REPORT (Run: {current_val_run_id})      \n"
    report += f"=================================================================\n"

    for task_id in task_ids:
        # Filter evidence for this specific task
        task_ev = [e for e in evidence_docs if e['task_id'] == task_id]
        if not task_ev: continue
            
        doc_id = task_ev[0]['npi_id']
        
        # 1. Baseline
        baseline = providers_col.find_one({"npi_id": doc_id})
        baseline_val = baseline.get('practice_phone')
        norm_base = normalize(baseline_val)
        
        # 2. Target (NPC)
        target_val = None
        try:
            r = requests.get(f"http://127.0.0.1:8000/lookup/{doc_id}")
            if r.status_code == 200: target_val = r.json()['practice_phone']
        except: pass
        norm_target = normalize(target_val)
        
        # 3. Confidence Calculation
        num, den = 0.0, 0.0
        source_logs = []
        
        # Add NPC (Primary)
        if target_val: 
            w = WEIGHTS["PrimaryRegistry"]; num += w; den += w
            source_logs.append(f"      [PrimaryRegistry] Val: {target_val:<16} | Agreed? YES (Target)")
            
        # Add Evidence
        for e in task_ev:
            w = WEIGHTS.get(e['source'], 0.0); den += w
            if normalize(e['value']) == norm_target: num += w
            match = "YES" if normalize(e['value']) == norm_target else "NO "
            source_logs.append(f"      [{e['source'][:15]:<15}] Val: {e['value']:<16} | Agreed? {match}")

        confidence = round(num / den, 4) if den > 0 else 0.0
        
        # 4. Status Determination
        qa_status = "VERIFIED_MATCH" if norm_base == norm_target else "MISMATCH_DETECTED"

        # 5. *** THE FIX: UPDATE BY NPI_ID ***
        # We update strictly by 'npi_id' to avoid any confusion with old task_ids
        update_result = priority_queue_col.update_one(
            {"npi_id": doc_id}, 
            {"$set": {
                "qa_status": qa_status,
                "confidence_score": confidence,
                "status": "QA_COMPLETED",  # Updates status for UI
                "qa_processed_at": datetime.utcnow()
            }}
        )

        # 6. Report Output
        report += f"\n[TASK: {task_id}] Doctor: {doc_id}\n"
        report += f"   Baseline (DB): '{baseline_val}'\n"
        report += f"   Target (NPC):  '{target_val}'\n"
        for log in source_logs: report += log + "\n"
        report += f"   >>> CONFIDENCE: {confidence}\n"
        report += f"   >>> STATUS:     {qa_status}\n"
        
        # Verification Line
        if update_result.modified_count > 0:
            report += f"   >>> DB UPDATE:  SUCCESS (Status -> QA_COMPLETED)\n"
        else:
            report += f"   >>> DB UPDATE:  FAILED (Doc not found?)\n"

    report += "\n=================================================================\n"
    return report

if __name__ == '__main__':
    app.run(port=5000)