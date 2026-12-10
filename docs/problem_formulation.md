# Problem formulation (Ananya, Week 1)

Draft for the problem-formulation slide. Edit, then present to the guide on Thursday.

1. **Sample:** one sample = one (run, service) pair.
2. **Label:** 1 if the service is the injected root cause, else 0.
3. **Ranking:** sort the model scores of all services within a run.
4. **Split:** by run ID, about 70/30 or 5-fold GroupKFold, so no run appears in both train and test.
5. **Evaluation:** Top-1, Top-3 and MRR, compared against two baselines.

Status: [ ] drafted  [ ] presented  [ ] approved by guide
