"""Salesforce Data Reception Webhook
Receives ABM account data and routes it through the signal router for action decisions.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from signal_router_json import route

app = FastAPI(title="Salesforce Data Reception Webhook")


class SalesforceABMData(BaseModel):
    account_id: str
    account_name: str
    Composite_ABM_Score: int
    ABM_Stage: str
    ABM_Tier: str
    persona_fit_score: int
    first_party_signals: List[str] = []
    second_party_signals: List[str] = []
    third_party_signals: List[str] = []
    is_customer: bool
    days_to_renewal: Optional[int] = None
    arr: int
    support_sentiment: str
    open_bug_count: int
    champion_active: bool
    modules_activated: int
    modules_purchased: int


@app.post("/webhook")
async def receive_salesforce_data(data: SalesforceABMData):
    """
    Webhook endpoint to receive Salesforce ABM data.
    Processes the data through the signal router and returns the recommended action.
    """
    try:
        account_dict = data.model_dump()
        result = route(account_dict)
        return {
            "status": "success",
            "received_account_id": data.account_id,
            "routing_decision": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
