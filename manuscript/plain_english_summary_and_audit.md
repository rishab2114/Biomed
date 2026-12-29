# The GIAB paper in plain English, and what the audit found

29 December 2026. For Mishra Rishab. This goes with the paper; it is not part of it.

## What the paper is about

Computer programs read DNA and list where a person differs from a standard reference. To test a program, scientists compare its list with an **answer key** made by a group called Genome in a Bottle (GIAB).

GIAB sometimes releases a new answer key. When it does, a program's score changes even if the program did not. The paper asks why.

There are two possible reasons:

1. **The new key covers more of the DNA**, often harder parts. (The paper calls this *scope*.)
2. **The answers themselves changed** in places both keys cover. (The paper calls this *truth*.)

## What we found

- **Mostly it is reason 1.** This was true in 40 of 41 sets of results, for each of the two kinds of DNA change we tested.
- **It held for a new person** (8 of 8) and for GIAB's newest key (8 of 8).
- **The changed answers do not treat all methods equally.** Methods using short DNA pieces lost about 0.09 points of recall (the share of real changes found). Methods using long pieces lost almost nothing, and gained about 0.10 points of precision (the share of reported changes that are right).
- **Why:** the old key said "no change here" at about 2,850 places in one person where other evidence says there is one. Long pieces can usually see these places. Short pieces mostly cannot.

## What went wrong, and what we changed

- **One of our five predictions failed.** We expected the changed answers to lower recall in at least 90% of results. It happened in 17 of 28 for one kind of DNA change and 18 of 28 for the other. The paper now says this openly, and the claim is limited to short-piece methods.
- **The earlier version was too broad.** It used only two programs, both with short pieces, so it could not show this. Asking for more data was the right call.

## What the audit checked

| Check | Result |
|---|---|
| Rebuild the paper's main tables and key sentences from the saved results | 58 of 58 match |
| Recompute the project's saved results from the stored records | All 13 checks match |
| Software tests | 123 pass |
| Look up all 17 references | All exist, and the details match |
| Retracted papers | None found. One (Krusche) has a publisher correction, now cited |

Two notes on references. The year of one (Mari) was wrong and is fixed. The permanent link for Olson 2026 does not open yet, although bioRxiv lists the paper under it, so a direct link was added.

## What is still weak

- **No outside expert has checked this.** The same project did the work and the audit.
- **The 28 results are not fully separate.** Many use the same program and the same DNA data, and all are from 2020.
- **Only two results use nanopore**, one of the two long-piece methods.
- **Extra files of two cited papers were not read** (Krusche, Olson 2026), because the sites refused. The paper says so. The Hansen files opened on a second try. They support our result, and one table in them seems to have its labels swapped.
- **A similar finding may exist that the search missed.** The closest earlier work (Wagner 2022) had already published one of the three parts for one result per person.

## Is it important?

It is a useful, careful measurement, not a big discovery. It helps people who compare DNA-reading programs avoid a wrong conclusion. It does not diagnose or treat anything.

## What only you can do

1. Ask one or two genomics researchers for comments before posting.
2. Add the version of the AI tool to the last section..
3. Check whether you need anyone's approval to post, and check bioRxiv's own rules.
4. Merge the pull request on GitHub, make a release, and put its tag in the paper where it says "[tag, to be added …]".
5. Read the whole paper yourself. As the only author, you need to be able to explain it.
