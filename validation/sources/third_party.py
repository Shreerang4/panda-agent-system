class ThirdPartySource:
    def __init__(self):
        self.source_name = "ThirdParty_Aggregator"

    def fetch_evidence(self, hospital_id, doctor_name):
        """
        Simulates a generic medical directory.
        For the demo, we intentionally return a DIFFERENT phone number
        to create a 'Conflict' that the next agent will have to resolve.
        """
        return {
            "data": {
                "practice_phone": "+91-99999-00000", # Intentionally wrong/stale
                "license_id": "Verified",
                "opd_timings": "10:00 AM - 5:00 PM"
            },
            "url": "https://med-directory-india.fake/search?q=" + doctor_name
        }