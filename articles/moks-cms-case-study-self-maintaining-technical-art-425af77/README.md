# Verification outcomes list and evidence-expiry rule from the case study

Compares the commands and code of one article with what it says about them:

- The outcomes list holds exactly seven fixed outcomes
- The outcomes are passed, failed, skipped, unsupported, environment_unavailable, evidence_expired and needs_human_verification
- A passed outcome with no verification date becomes evidence_expired
- A passed outcome older than the limit becomes evidence_expired
- A recent passed outcome stays passed
- Skipped, unsupported and unavailable outcomes are never changed into a pass
- The article lists eight maintenance statuses
- Each of the three pull requests was deployed after it was merged

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
