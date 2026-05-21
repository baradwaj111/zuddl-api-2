# Zuddl API
# ABM Signal Router

A lightweight Python FastAPI webhook that receives Salesforce account data and routes it through a decision layer for action recommendations.

## Core Features

Gate-first routing approach:
1. **Safety & Health** - Block revenue plays on unhealthy accounts
2. **Adoption & Champions** - Prevent expansion if adoption is poor
3. **Commercial Timing** - Flag renewal risks early
4. **ABM Tier & Signals** - Route based on account tier and engagement signals
5. **Nurture Fallback** - Send weak signals to marketing nurture

## Quick Start

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Locally
```bash
python3 salesforce_data_reception.py
```

Server runs on `http://localhost:8000`

### Test the Webhook
```bash
python3 calls_req.py
```

## API Endpoints

**POST /webhook** - Receive Salesforce ABM data
```bash
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -d @- << 'EOF'
{
  "account_id": "ACC-001",
  "account_name": "Acme Corp",
  "Composite_ABM_Score": 88,
  "ABM_Stage": "Engaged",
  "ABM_Tier": "1:1",
  "persona_fit_score": 90,
  "first_party_signals": ["pricing_page"],
  "second_party_signals": ["webinar"],
  "third_party_signals": ["demo_request"],
  "is_customer": false,
  "days_to_renewal": null,
  "arr": 120000,
  "support_sentiment": "neutral",
  "open_bug_count": 0,
  "champion_active": true,
  "modules_activated": 0,
  "modules_purchased": 0
}
EOF
```

**GET /health** - Health check
```bash
curl http://localhost:8000/health
```

## Response Example

```json
{
  "status": "success",
  "received_account_id": "ACC-001",
  "routing_decision": {
    "account_id": "ACC-001",
    "account_name": "Acme Corp",
    "action_type": "ae_outreach",
    "assignee_role": "AE",
    "priority": "P0",
    "priority_score": 0.784,
    "rationale": "1:1 account, score 88, Engaged stage, signals: ['pricing_page', 'webinar', 'demo_request']. High intent. AE should act within 6h.",
    "requires_approval": true
  }
}
```

## Files

- `salesforce_data_reception.py` - FastAPI webhook server
- `signal_router_json.py` - ABM decision logic and routing gates
- `calls_req.py` - Test client to send sample requests
- `requirements.txt` - Python dependencies

## Deployment

### AWS Lambda (Recommended)
```bash
zappa init
zappa deploy dev
```

### Railway.app
1. Push code to GitHub
2. Connect repo to Railway
3. Railway auto-deploys on every push

## Action Types

| Action | Role | Priority | Notes |
|--------|------|----------|-------|
| ae_outreach | AE | P0/P1 | High-intent new logo |
| sdr_sequence_enroll | SDR | P1/P2 | Medium engagement |
| renewal_risk | CSM | P0 | Renewal urgency |
| expansion_play | AE | P1 | Upsell opportunity |
| support_escalation | CSM | P0 | Health issues |
| adoption_followup | CSM | P1 | Low usage |
| nurture | Marketing | P3 | Early stage/weak signal |
