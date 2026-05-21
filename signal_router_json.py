"""Signal Router - ABM Decision Layer

The decision logic is gate-first:
1. Safety and health
2. Adoption and champion check
3. Commercial timing
4. ABM tier and signal combination
5. Nurture fallback

Priority score only ranks urgency. It does not override the gates.
"""

import json


TIER_WEIGHT = {"1:1": 1.0, "1:Few": 0.7, "1:Many": 0.4}

STAGE_URGENCY = {
    "real_time": 1.0,
    "stage_change": 0.8,
    "score_threshold": 0.6,
    "time_based": 0.4,
}


def _all_signals(account):
    return (
        account.get("first_party_signals", [])
        + account.get("second_party_signals", [])
        + account.get("third_party_signals", [])
    )


def _is_post_sales(account):
    return account.get("is_customer", False) or account.get("ABM_Stage") == "Customer"


def _health_is_poor(account):
    return (
        account.get("support_sentiment", "neutral") == "negative"
        or account.get("open_bug_count", 0) >= 3
    )


def _adoption_gap(account):
    modules_purchased = account.get("modules_purchased", 0)
    modules_activated = account.get("modules_activated", 0)
    if modules_purchased == 0:
        return False
    return modules_activated < modules_purchased


def _signal_strength(signals):
    high_intent = {"pricing_page", "demo_request", "trial_signup"}
    mid_intent = {"webinar", "case_study", "feature_page"}
    hits_high = len([signal for signal in signals if signal in high_intent])
    hits_mid = len([signal for signal in signals if signal in mid_intent])
    if hits_high >= 1 and hits_mid >= 1:
        return "high"
    if hits_high >= 2:
        return "high"
    if hits_high == 1 or hits_mid >= 2:
        return "medium"
    return "low"


def _priority_score(account, signal_urgency_type):
    abm_score = account.get("Composite_ABM_Score", 0)
    abm_tier = account.get("ABM_Tier", "1:Many")
    arr = account.get("arr", 0)
    abm_component = (abm_score / 100) * 0.35
    urgency_component = STAGE_URGENCY.get(signal_urgency_type, 0.6) * 0.30
    tier_component = TIER_WEIGHT.get(abm_tier, 0.4) * 0.20
    arr_component = min(arr / 500000, 1.0) * 0.15
    return round(abm_component + urgency_component + tier_component + arr_component, 3)


def route(account):
    post_sales = _is_post_sales(account)
    signals = _all_signals(account)
    signal_strength = _signal_strength(signals)
    account_id = account.get("account_id")
    account_name = account.get("account_name")
    abm_score = account.get("Composite_ABM_Score", 0)
    abm_stage = account.get("ABM_Stage")
    abm_tier = account.get("ABM_Tier", "1:Many")
    persona_fit_score = account.get("persona_fit_score", 0)
    days_to_renewal = account.get("days_to_renewal")

    if post_sales and _health_is_poor(account):
        score = _priority_score(account, "real_time")
        risk_flags = []
        if account.get("support_sentiment") == "negative":
            risk_flags.append("negative support sentiment")
        if account.get("open_bug_count", 0) >= 3:
            risk_flags.append(f"{account.get('open_bug_count')} open bugs")
        if not account.get("champion_active", True):
            risk_flags.append("champion has left or changed role")
        if _adoption_gap(account):
            risk_flags.append(f"only {account.get('modules_activated', 0)}/{account.get('modules_purchased', 0)} modules activated")
        if days_to_renewal is not None and days_to_renewal <= 60:
            risk_flags.append(f"renewal in {days_to_renewal} days")
        return {
            "account_id": account_id,
            "account_name": account_name,
            "action_type": "support_escalation",
            "assignee_role": "CSM",
            "priority": "P0",
            "priority_score": score,
            "rationale": f"Revenue plays blocked. Active risk signals: {', '.join(risk_flags)}. CSM should resolve health issues before any commercial action.",
            "requires_approval": False,
        }

    if post_sales and (_adoption_gap(account) or not account.get("champion_active", True)):
        score = _priority_score(account, "time_based")
        reason = []
        if _adoption_gap(account):
            reason.append(f"only {account.get('modules_activated', 0)}/{account.get('modules_purchased', 0)} modules activated")
        if not account.get("champion_active", True):
            reason.append("champion has left or changed role")
        return {
            "account_id": account_id,
            "account_name": account_name,
            "action_type": "adoption_followup",
            "assignee_role": "CSM",
            "priority": "P1",
            "priority_score": score,
            "rationale": f"Expansion paused because {', '.join(reason)}. CSM should resolve this before any revenue play.",
            "requires_approval": False,
        }

    if post_sales and days_to_renewal is not None and days_to_renewal <= 60:
        if signal_strength in ("low", "medium"):
            score = _priority_score(account, "time_based")
            return {
                "account_id": account_id,
                "account_name": account_name,
                "action_type": "renewal_risk",
                "assignee_role": "CSM",
                "priority": "P0",
                "priority_score": score,
                "rationale": f"Renewal in {days_to_renewal} days and engagement is {signal_strength}. Immediate CSM outreach needed.",
                "requires_approval": True,
            }

    if post_sales and not _adoption_gap(account) and abm_score >= 65:
        score = _priority_score(account, "score_threshold")
        return {
            "account_id": account_id,
            "account_name": account_name,
            "action_type": "expansion_play",
            "assignee_role": "AE",
            "priority": "P1",
            "priority_score": score,
            "rationale": f"Customer score {abm_score}, full adoption confirmed. Expansion opportunity queued for AE review.",
            "requires_approval": True,
        }

    if abm_score >= 70 and abm_stage == "Engaged":
        if signal_strength == "high":
            if abm_tier == "1:1":
                score = _priority_score(account, "stage_change")
                return {
                    "account_id": account_id,
                    "account_name": account_name,
                    "action_type": "ae_outreach",
                    "assignee_role": "AE",
                    "priority": "P0" if abm_score >= 85 else "P1",
                    "priority_score": score,
                    "rationale": f"1:1 account, score {abm_score}, Engaged stage, signals: {signals}. High intent. AE should act within 6h.",
                    "requires_approval": True,
                }
            score = _priority_score(account, "stage_change")
            return {
                "account_id": account_id,
                "account_name": account_name,
                "action_type": "sdr_sequence_enroll",
                "assignee_role": "SDR",
                "priority": "P1",
                "priority_score": score,
                "rationale": f"{abm_tier} account, score {abm_score}, strong signal combination: {signals}. Enroll in tier sequence.",
                "requires_approval": abm_tier == "1:Few",
            }
        if signal_strength == "medium" and persona_fit_score >= 70:
            score = _priority_score(account, "score_threshold")
            return {
                "account_id": account_id,
                "account_name": account_name,
                "action_type": "sdr_sequence_enroll",
                "assignee_role": "SDR",
                "priority": "P2",
                "priority_score": score,
                "rationale": f"Score {abm_score}, persona fit {persona_fit_score}. Signal combination is moderate but persona is strong, so SDR follow-up is appropriate.",
                "requires_approval": False,
            }

    score = _priority_score(account, "time_based")
    return {
        "account_id": account_id,
        "account_name": account_name,
        "action_type": "nurture",
        "assignee_role": "Marketing",
        "priority": "P3",
        "priority_score": score,
        "rationale": f"Score {abm_score}, stage {abm_stage}, signal strength: {signal_strength}. Not enough signal for rep action. Keep in nurture.",
        "requires_approval": False,
    }


if __name__ == "__main__":
    account_json = {
        "account_id": "ACC-001",
        "account_name": "Acme Corp",
        "Composite_ABM_Score": 88,
        "ABM_Stage": "Engaged",
        "ABM_Tier": "1:1",
        "persona_fit_score": 90,
        "first_party_signals": ["pricing_page"],
        "second_party_signals": ["webinar"],
        "third_party_signals": ["demo_request"],
        "is_customer": False,
        "days_to_renewal": None,
        "arr": 120000,
        "support_sentiment": "neutral",
        "open_bug_count": 0,
        "champion_active": True,
        "modules_activated": 0,
        "modules_purchased": 0,
    }
    result = route(account_json)
    print(json.dumps(result, indent=2))
