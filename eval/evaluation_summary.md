# Brand Extraction Evaluation

| Precision | Recall | F1 | True positives | False positives | False negatives |
|---:|---:|---:|---:|---:|---:|
| 0.973 | 0.959 | 0.966 | 71 | 2 | 3 |

This result uses the updated matcher on the 30 saved evaluation articles' cached text.

## Changes tested

| Change | Purpose |
|---|---|
| Added the 48 previously out-of-vocabulary gold brands | Finds brands such as Tory Burch, J.Crew, Cartier, Miu Miu, and Louis Vuitton. |
| Complete-name matching | Prevents `COS` matching inside “cosmetics” and `AG` matching inside “growing”. |
