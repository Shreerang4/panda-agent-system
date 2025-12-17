# PANDA – Master Agent Dashboard 🐼
### Intelligent Task Prioritization & NPC-Standardized Verification

PANDA is an automated healthcare data integrity system designed to prioritize, scrape, and verify provider information against national standards. By utilizing a three-agent pipeline, the system ensures that hospital records are accurate and synchronized with the **National Provider Council (NPC)** registry.

---

## 🛠️ The 3-Agent Pipeline



1.  **Agent 1: Master Agent (Prioritization)**
    * Analyzes the local database for "stale" records based on the last verification date.
    * Uses a weighted algorithm: $Score = (Days Stale / 365.0) + (1.0 \text{ if Critical Role else } 0.0)$.
    * Promotes high-priority tasks to the "Verify Now" dashboard column.

2.  **Agent 2: Validation Agent (Scraping)**
    * Acts as an automated scraper targeting specific hospital web portals.
    * Extracts standardized NPC fields: `npi_id`, `practice_phone`, and `practice_address`.
    * Stores the scraped "Evidence" in a temporary validation collection.

3.  **Agent 3: Quality Assurance Agent (Verification)**
    * Performs a live API lookup against the **NPC Registry (The Universal Truth)**.
    * Compares the scraped evidence against the registry record.
    * Generates a **Confidence Score** (0-100%) and a final **VERIFIED** or **FLAGGED** verdict.

---

## 📋 Standardized Field Schema
To ensure interoperability, this project strictly follows the **NPC Registry** data structure:
* **`npi_id`**: Unique 10-digit National Provider Identifier.
* **`first_name` / `last_name`**: Provider legal names.
* **`practice_phone`**: Verified contact number.
* **`practice_address`**: Full physical location of the practice.
* **`registration_status`**: Current standing with the NPC.

---

## 🚀 Quick Start

### 1. Setup Environment
Ensure you have MongoDB running locally and install dependencies:
```bash
pip install flask pymongo requests
