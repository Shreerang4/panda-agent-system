from flask import Flask, jsonify

app = Flask(__name__)

# THE UNIVERSAL TRUTH (Target Values)
NPC_REGISTRY = {
    # --- VERIFY NOW GROUP (Critical) ---
    "AP001": { "npi_id": "AP001", "practice_phone": "+91-44-2829-3333" }, # Rajesh (Correct Target)
    "FT002": { "npi_id": "FT002", "practice_phone": "+91-22-6799-4444" }, # Anjali (Correct Target)
    "VK004": { "npi_id": "VK004", "practice_phone": "+91-80-2222-3333" }, # Vikram (Correct Target)

    # --- PRIORITY QUEUE GROUP (Safe) ---
    "AI003": { "npi_id": "AI003", "practice_phone": "+91-11-2658-8500" },
    "PR005": { "npi_id": "PR005", "practice_phone": "+91-40-2360-7777" },
    "AM006": { "npi_id": "AM006", "practice_phone": "+91-33-2222-8888" }
}

@app.route('/lookup/<npi_id>', methods=['GET'])
def lookup(npi_id):
    provider = NPC_REGISTRY.get(npi_id)
    return jsonify(provider) if provider else (jsonify({"error": "Not Found"}), 404)

if __name__ == '__main__':
    app.run(port=8000)