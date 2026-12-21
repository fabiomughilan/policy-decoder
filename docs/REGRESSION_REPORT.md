# Regression report: recorded-baseline -> simulated-degraded
> DEMO: the 'after' run is a simulated degraded model, to show the report format. Not a real model comparison.

| metric | before | after |
|---|---|---|
| accuracy | 1.0 | 0.877 |
| groundedness | 1.0 | 0.885 |
| hallucinated | 0 | 12 |

Regressed fields: **28**, fixed: **0**, still failing: 0.
Causes of regressions: agent=16, grounding=12

| policy | field | change | cause | expected | before | after |
|---|---|---|---|---|---|---|
| sample_health | sum_insured | regressed | agent | 5,00,000 | Rs. 5,00,000 per policy year | Rs. 6,11,111 per policy year |
| sample_health | premium | regressed | agent | 12,400 | Rs. 12,400 per year | None |
| sample_health | room_rent_limit | regressed | agent | 1% of the Sum Insured | 1% of the Sum Insured per day | None |
| sample_health | exclusions | regressed | agent | cosmetic surgery | cosmetic surgery, dental (unless accident), adventure sports, treatment outside India | None |
| syn_01 | room_rent_limit | regressed | grounding | 1% of the Sum Insured | 1% of the Sum Insured | 1% of the Sum Insured |
| syn_01 | exclusions | regressed | agent | war and nuclear risks | war and nuclear risks | None |
| syn_02 | room_rent_limit | regressed | grounding | Rs. 5,000 | Rs. 5,000 | Rs. 5,000 |
| syn_02 | exclusions | regressed | agent | self-inflicted injury | self-inflicted injury | None |
| syn_03 | room_rent_limit | regressed | grounding | 2% of the Sum Insured | 2% of the Sum Insured | 2% of the Sum Insured |
| syn_03 | sub_limits | regressed | agent | Rs. 60,000 | Rs. 60,000 | None |
| syn_04 | sub_limits | regressed | grounding | Rs. 30,000 | Rs. 30,000 | Rs. 30,000 |
| syn_04 | exclusions | regressed | agent | self-inflicted injury | self-inflicted injury | None |
| syn_05 | exclusions | regressed | grounding | treatment outside India | treatment outside India | treatment outside India |
| syn_05 | claim_process | regressed | agent | 24 hours | 24 hours | None |
| syn_06 | sub_limits | regressed | grounding | Rs. 30,000 | Rs. 30,000 | Rs. 30,000 |
| syn_06 | exclusions | regressed | agent | adventure sports injuries | adventure sports injuries | None |
| syn_07 | room_rent_limit | regressed | grounding | 2% of the Sum Insured | 2% of the Sum Insured | 2% of the Sum Insured |
| syn_07 | exclusions | regressed | agent | cosmetic surgery | cosmetic surgery | None |
| syn_08 | room_rent_limit | regressed | grounding | 2% of the Sum Insured | 2% of the Sum Insured | 2% of the Sum Insured |
| syn_08 | exclusions | regressed | agent | self-inflicted injury | self-inflicted injury | None |
| syn_09 | room_rent_limit | regressed | grounding | Rs. 5,000 | Rs. 5,000 | Rs. 5,000 |
| syn_09 | sub_limits | regressed | agent | Rs. 30,000 | Rs. 30,000 | None |
| syn_10 | exclusions | regressed | grounding | war and nuclear risks | war and nuclear risks | war and nuclear risks |
| syn_10 | claim_process | regressed | agent | 48 hours | 48 hours | None |
| syn_11 | sub_limits | regressed | grounding | Rs. 30,000 | Rs. 30,000 | Rs. 30,000 |
| syn_11 | exclusions | regressed | agent | self-inflicted injury | self-inflicted injury | None |
| syn_12 | room_rent_limit | regressed | grounding | 1% of the Sum Insured | 1% of the Sum Insured | 1% of the Sum Insured |
| syn_12 | sub_limits | regressed | agent | Rs. 30,000 | Rs. 30,000 | None |

_Cause guide: data = label/document problem; grounding = quote not on cited page; agent = wrong or missing value with a real quote._
