# P1 Failed delivery triage

## How to run

```
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501

Tests: `python test_triage.py`

## Assumptions I made

- The retry limit means 3 failed attempts in total, not 1 attempt plus 3 retries. A shipment with 3 or more failed attempts goes back to the seller (SF1004, SF1007 with 3; SF2001 with 4).
- ADDRESS_ISSUE is retried the same way as CUSTOMER_UNREACHABLE and counts toward the limit.
- Damaged wins over refused. SF1017 was refused twice and then damaged, so it is escalated, not returned.
- A DELIVERED attempt followed by a later failed attempt is a data conflict and is escalated (SF2002).
- An outcome outside DELIVERED, CUSTOMER_UNREACHABLE, ADDRESS_ISSUE, REFUSED, DAMAGED is escalated (LOST_IN_TRANSIT on SF2006).
- A shipment whose latest attempt is DELIVERED is done and left out of the table, even after earlier failures (SF1019, SF1022).
- Outcome text is trimmed, uppercased and has spaces replaced by underscores, so " customer unreachable" (SF2004) counts as CUSTOMER_UNREACHABLE.
- Exact duplicate rows are counted once (SF1001 appears twice with identical values).
- The table and the hub filter use the hub of the latest attempt. SF1017 was attempted at BLR-WHFD, PNQ-HADP and BLR-WHFD, so it is listed under BLR-WHFD.
- A blank hub becomes UNKNOWN (SF2005).
- An attempt time that cannot be parsed sends the shipment to support. The current file has no such rows.
- COD amount and payment mode are not used. Some rows are COD with amount 0, which I did not treat as an error.

## One thing the AI got wrong and how I caught it

The problem says a shipment "can be retried at most 3 times". The AI read this as a first attempt plus 3 retries, so it only returned a shipment to the seller after 4 failed attempts. With that rule, SF1004 and SF1007 (3 failed attempts each) came out as "Retry tomorrow" instead of "Return to seller", and my decision tests did not pass.

I went back to the problem statement and worked out that the limit means 3 failed attempts in total. I explained this to the AI, it changed the check to 3 or more failed attempts, and all tests passed.

## One bug I hit and how I fixed it

The first time I tried to run the app it didn't start, because some of the Python packages it needs was not installed in my environment. I listed them in `requirements.txt` (streamlit and pandas), ran `pip install -r requirements.txt`, and started the app again with `streamlit run app.py`. This time it loaded at http://localhost:8501 and the table and hub filter worked.

## What I would do with more time

## What I would do with more time

- **Validate business assumptions:** Confirm with the operations team whether the retry limit means three total attempts or three retries after the initial attempt. Under the latter interpretation, SF1004 and SF1007 would change from *Return to seller* to *Retry tomorrow*.

- **Support daily ingestion:** Add a file uploader so each evening's CSV can be loaded without manually replacing the existing file in `data/`.

- **Implement incremental ETL:** Append each evening's attempts to a persistent attempts table, deduplicate records, and maintain a file-ingestion log to track processed files. Use file-level tracking rather than the latest timestamp as a watermark because attempts can arrive out of order, as seen with SF1019 and SF1022. Recompute decisions only for affected shipments, using their complete attempt histories.

- **Introduce predictive retry prioritization:** Once sufficient historical data is available across hubs, train a model using features such as hub, time of day, attempt number and previous outcomes to estimate the probability of successful delivery on the next attempt. Use this probability to prioritize eligible retries, while keeping business rules such as damaged shipments, refused deliveries and retry limits as hard constraints.

- **Move towards real-time event processing:** At production scale, replace nightly CSV ingestion with delivery-attempt events from a streaming platform such as Kafka. Persist these events in the same attempts store so that decisions can be updated throughout the day, while the evening triage reads from the accumulated history.
