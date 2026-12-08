# Retrieval limitation probe (backend: lsa)

| Query | Retrieved (cosine) | Acceptable | Top-1 correct | Correct in top-3 |
|---|---|---|---|---|
| giant animals that lived before humans | E20 (0.68), E19 (0.53), E24 (0.44) | E20, E24 | PASS | yes |
| how did sailors find their way across the sea | E27 (0.60), E25 (0.57), E19 (0.52) | E25, E27, E29 | PASS | yes |
| something to do with my kids | E23 (0.79), E20 (0.63) | E12, E20, E23, E26 | PASS | yes |
| ancient writing | E02 (0.64), E30 (0.61), E01 (0.48) | E02, E04, E05 | PASS | yes |
| how does lightning work | E12 (0.89), E17 (0.49) | E12 | PASS | yes |
| paintings with lots of blue | E19 (0.91), E14 (0.51), E13 (0.32) | E14 | FAIL | yes |
| pirate gold | E28 (1.00) | E28 | PASS | yes |
| what is the earth made of | E07 (0.55), E22 (0.51), E29 (0.42) | E10, E22 | FAIL | yes |
| Egyptian mummies | E05 (0.99), E01 (0.88) | E01, E05 | PASS | yes |
| robots and machines | E15 (1.00) | E08, E15 | PASS | yes |

**Top-1 correct: 8/10. Acceptable exhibit anywhere in top-3: 10/10.**