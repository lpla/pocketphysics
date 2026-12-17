# Experiment inventory

The [December inventory](inventory.csv) covers the 90 metadata-bearing
entries in the local benchmarks directory when the fork was reviewed.
Of these, 88 had a results.csv. For 51, the SHA-256 already matched a file
in [published research](../../research/results/). The other 37 are preserved
here with their available summaries, manifests and metadata. The two
host-only entries are staging copies from [world-save](../../research/results/world-save/).
Paths in the final column start at the repository root. Equality applies
only to the indicated CSV. It does not imply matching configuration files.

Read `dirty=True` as “working copy with unpublished edits at measurement time”.
Its commit identifies a starting point only. Older absolute paths in ROM lists
are shortened to REPO. Some experimental builds no longer have recoverable
source changes. A passed assertion in this inventory alone cannot promote a
candidate. Use [the results index](../../research/results/) for accepted builds.
The [two DeSmuME tests](desmume-comparison/) are a separate additional check.

This is a research record. Tool downloads, third-party checkouts, transient
compiler products, generated source trees, emulator caches and duplicate
disk images remain local. Historical source searches are documented in
[reconstruction](../reverse-engineering.md). See the [archive member study](../../research/results/deflate-study/)
for the preserved negative results and scripts. There is no separate release
branch for these exploratory trials.
