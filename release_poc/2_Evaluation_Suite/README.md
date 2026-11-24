# 2_Evaluation_Suite

- benchmarks/            bench60.json (60 briefs, earlier rounds), final24b.json (24 briefs), valid44.json (44 held-out briefs), final24b_labels.json
- run_logs/              raw logs of every reported run (V19, V20, V20 with normalizers, V22 on final24b and valid44)
- run_logs/fresh_environment_check_nov22.log   the November 22 fresh environment run of the package (setup, quickstart, 44 brief greedy run, comparison with reference outputs)
- run_logs/base_valid44_nov22.log   the untuned base model on the 44 held-out briefs, then the adapter again, run from the final package
- reference_outputs/     the specifications produced by the shipped stack on valid44 (greedy run), for comparison
- reference_specs/       reference model specifications for final24b (used in the comparison arm)
- reference_outputs/V20n_final24b_6runs/   the shipped stack's specifications on final24b, six runs (greedy and five sampled), used for the palette comparison
- palette_final24b_results.json   palette match of the shipped stack and the reference specifications on final24b at four tolerances
- legacy_round1_6_code/  the scripts used for the 60 brief rounds (rounds 1 to 6), kept as they were at the time

Reproducible today: final24b and valid44, with the scripts in 3_Adapter (run_eval.sh).
Reported from earlier records: the 60 brief baseline and rounds 2 to 6. They were produced by the earlier pipeline in legacy_round1_6_code and are not re-run by the current scripts.
Scoring definitions are in document 2 (Baseline Evaluation Suite and Scoring Criteria). The current scorer is 3_Adapter/scripts/score_run.py.
