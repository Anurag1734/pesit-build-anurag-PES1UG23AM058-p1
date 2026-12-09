from triage import ESCALATE, RETRY, RETURN, build_triage_table, load_attempts

df = load_attempts()
table = build_triage_table(df)

assert df["shipment_id"].nunique() == 36, df["shipment_id"].nunique()
assert len(table) == 26, len(table)


def ids(frame, decision):
    return sorted(frame.loc[frame["decision"] == decision, "shipment_id"])


assert ids(table, RETRY) == sorted(
    "SF1001 SF1003 SF1008 SF1013 SF1014 SF1018 SF1021 SF1025 SF1026 SF1029 SF2004".split()
), ids(table, RETRY)
assert ids(table, RETURN) == sorted("SF1004 SF1005 SF1007 SF1010 SF2001".split()), ids(table, RETURN)
assert ids(table, ESCALATE) == sorted(
    "SF1009 SF1011 SF1017 SF1024 SF1027 SF1028 SF1030 SF2002 SF2005 SF2006".split()
), ids(table, ESCALATE)

row = table.set_index("shipment_id")
assert row.loc["SF1001", "attempts"] == 1  # duplicate row removed
assert "SF1019" not in row.index and "SF1022" not in row.index  # delivered last, after earlier failures
assert row.loc["SF2005", "hub"] == "UNKNOWN"  # blank hub
assert row.loc["SF1017", "hub"] == "BLR-WHFD"  # hub from latest attempt

kora = table[table["hub"] == "BLR-KORA"]
assert len(ids(kora, RETRY)) == 6, ids(kora, RETRY)
assert len(ids(kora, RETURN)) == 1, ids(kora, RETURN)
assert len(ids(kora, ESCALATE)) == 2, ids(kora, ESCALATE)

print("All tests passed")
