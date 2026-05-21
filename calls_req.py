import requests

data = {
    "account_id": "ACC-009",
    "account_name": "Acaa Corp",
    "Composite_ABM_Score": 88,
    "ABM_Stage": "Engaged",
    "ABM_Tier": "1:1",
    "persona_fit_score": 90,
    "first_party_signals": ["pricing_page"],
    "second_party_signals": ["webinar"],
    "third_party_signals": ["demo_request"],
    "is_customer": True,
    "arr": 120000,
    "support_sentiment": "neutral",
    "open_bug_count": 6,
    "champion_active": False,
    "modules_activated": 0,
    "modules_purchased": 0
}

response = requests.post("http://localhost:8000/webhook", json=data)
print(response.json())
print("Request completed")
