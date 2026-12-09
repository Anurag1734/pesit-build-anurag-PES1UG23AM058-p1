from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).parent / "data" / "p1_delivery_attempts.csv"

KNOWN_OUTCOMES = {"DELIVERED", "CUSTOMER_UNREACHABLE", "ADDRESS_ISSUE", "REFUSED", "DAMAGED"}
MAX_ATTEMPTS = 3

RETRY = "Retry tomorrow"
RETURN = "Return to seller"
ESCALATE = "Escalate to support"


def load_attempts(path=DATA_PATH):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df.apply(lambda col: col.str.strip())
    df["outcome"] = df["outcome"].str.upper().str.replace(" ", "_")
    df["hub"] = df["hub"].replace("", "UNKNOWN")
    df = df.drop_duplicates()
    df["attempted_at"] = pd.to_datetime(df["attempted_at"], format="%Y-%m-%d %H:%M", errors="coerce")
    df = df.sort_values(["shipment_id", "attempted_at"], kind="stable").reset_index(drop=True)
    return df


def decide_shipment(group):
    """group: one shipment's attempts, sorted by time. Returns (decision, reason) or None if delivered."""
    outcomes = list(group["outcome"])

    if group["attempted_at"].isna().any():
        return ESCALATE, "Unreadable attempt timestamp"
    if outcomes[-1] == "DELIVERED":
        return None
    if "DELIVERED" in outcomes:
        return ESCALATE, "Data conflict: failed attempt after DELIVERED"
    if "DAMAGED" in outcomes:
        return ESCALATE, "Parcel damaged"
    unknown = sorted(set(outcomes) - KNOWN_OUTCOMES)
    if unknown:
        return ESCALATE, f"Unknown outcome: {', '.join(unknown)}"
    if "REFUSED" in outcomes:
        return RETURN, "Customer refused parcel"
    if len(outcomes) >= MAX_ATTEMPTS:
        return RETURN, f"Retry limit reached ({len(outcomes)} failed attempts)"
    return RETRY, f"{outcomes[-1]}, attempt {len(outcomes)} of {MAX_ATTEMPTS}"


def build_triage_table(df):
    rows = []
    for shipment_id, group in df.groupby("shipment_id", sort=True):
        result = decide_shipment(group)
        if result is None:
            continue
        decision, reason = result
        latest = group.iloc[-1]
        rows.append({
            "shipment_id": shipment_id,
            "hub": latest["hub"],
            "attempts": len(group),
            "latest_outcome": latest["outcome"],
            "last_attempt_at": latest["attempted_at"],
            "decision": decision,
            "reason": reason,
        })
    return pd.DataFrame(rows, columns=["shipment_id", "hub", "attempts", "latest_outcome",
                                       "last_attempt_at", "decision", "reason"])
