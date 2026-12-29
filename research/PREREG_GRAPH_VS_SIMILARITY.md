# Preregistration: does the graph find overlooked links better than a similar-meaning search?

Committed on 29 December 2026, **before any similarity score or any new pair count was computed**.

## Why

The graph beat equally common concepts in the [frequency-matched test](BIOMED_FREQUENCY_MATCHED_BRIDGE.md), but that report left the key comparison open. The upgraded Cross Engine (`e7ac5fc`) found that its path score did not beat plain concept similarity, and its 40-question main run found no detectable difference between graph paths and retrieval (3.75% against 2.75%, p = 0.43). This is a much larger test of the same question.

## Data

- The whole PubMed 2026 baseline: publication year and MeSH descriptors for each article, as scanned before.
- **Six cutoffs with separate three-year outcome windows:** 2007, 2010, 2013, 2016, 2019 and 2022. The last window is 2023–2025.
- The MeSH vocabulary **of each cutoff year**, so later concepts cannot enter.
- **Every proposable concept is an anchor**, instead of a sample of 1,000.

Concept rules are unchanged: 100–50,000 articles up to the cutoff, bridges with at least 100. Candidates are from a different top-level MeSH category and share **zero** articles with the anchor.

## Arms (3 proposals per anchor, from the same candidates)

1. **Graph:** the two-hop path score, unchanged.
2. **Meaning (modern):** cosine similarity of `bge-small-en-v1.5` embeddings of the concept name and its scope note from that year's MeSH. The model was trained on later text, so it may know later links. That bias **favours similarity**.
3. **Meaning (time-safe):** TF-IDF and a 200-dimension SVD on the same text, fitted on that year's MeSH only.
4. **Combined:** reciprocal-rank fusion (k = 60) of arms 1 and 2.
5. **Controls:** for arms 1, 2 and 4, an equally common candidate drawn from the 20 nearest by article count (25% caliper). Also uniform random.

## Outcomes

- **Primary:** at least one article indexed with both concepts in the window.
- **Stricter:** at least three.

## Decision rule

Pairs count once per arm and window. The estimate is the mean of the six window differences. Intervals come from a bootstrap over concepts (1,000 resamples), keeping each concept's weight the same in every window.

- **The graph wins** if graph − meaning (modern) is above zero with the interval excluding zero, it is positive in at least 5 of 6 windows, **and** the same holds after subtracting each arm's own equally-common control. The last condition stops an arm winning by picking common concepts.
- **Similarity wins** if the interval for graph − meaning (modern) is below zero. Then BioMed should use similarity, and stop claiming that the graph is special for finding links.
- **Otherwise** no clear winner, and the simpler method is preferred.
- **Does the graph add anything?** Combined − meaning (modern) above zero, interval excluding zero.
- If the graph beats only the time-safe arm, the comparison is reported as unresolved because of model leakage.

## Limits known in advance

- The graph's own results at 2020 and 2022 are known for 1,000 anchors each. The similarity results are not known at any cutoff.
- The graph and the outcome are both co-indexing, which may favour the graph. Similarity uses only text.
- Co-indexing is not proof that a link was tested or useful. MeSH terms on old articles were re-mapped, and NLM automated much of its indexing in 2022.
- A small general embedding model is used. A larger or biomedical one could do better.

## Amendment 1 (29 December 2026): does learning help?

The owner asked whether a system that learns would recommend better. Added **before any score or pair count from this test was computed**.

- **Training is only on the past.** To propose at cutoff T, the model learns from the earlier cutoffs whose outcome windows ended by T. 2007 is training only, so there are **five test windows** (2010–2022).
- **Shortlist per anchor:** the union of the top 30 by graph score, by time-safe similarity, by modern similarity (second model only), and by graph score times the square root of the candidate's article count.
- **Model:** scikit-learn `HistGradientBoostingClassifier`, default settings, fixed seed, at most 1,500,000 training rows. No tuning. It predicts "at least one shared article in the window".
- **Features:** graph score, number of shared bridges, time-safe similarity, article counts, share of articles from the last 3 years, and number of partners, for both concepts.
- **Two versions:** *learned* uses only time-safe inputs (this is the one that decides). *Learned plus* adds modern similarity, which may leak later knowledge.
- **Equally-common control** for the learned picks, as for the other arms.
- **Learning helps** if learned − combined is above zero over the five windows, with the interval excluding zero, it is positive in at least 4 of 5, **and** the same holds after subtracting each arm's own equally-common control. If only the first part holds, the model mostly learned to pick common concepts, and it is reported that way.
- **Also reported:** the hit rate among the 100 and 1,000 most confident proposals per window, for each ranking.

If learning helps, the same model trained on all six windows will make proposals from data up to 2025, and they will be committed as **dated forecasts** to be checked later. Predicting which concepts get indexed together is not the same as recommending a *good* experiment. That needs expert judgement.

## Deviations

None so far.
