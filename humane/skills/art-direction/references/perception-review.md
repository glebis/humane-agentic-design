# Perception and design review

Ask the person which three to five criteria matter for this brief and what
failure would make a version unusable. Offer the menu below (12); don't require
ratings for every item. Agree on the intended first element and reader takeaway
before looking at predictions. Compare identical content at the target size.

| Criterion | What to look for |
| --- | --- |
| First focal point | Is the intended element what people report noticing? |
| Reading order | Can someone name the next two elements without prompting? |
| Clarity | Can someone state the intended takeaway without the author? |
| Legibility | Does the longest label and smallest real type read at target size? |
| Contrast and accessibility | Are necessary labels and distinctions still visible without color alone? |
| Color energy | Does the palette feel as energetic or calm as requested, without derailing the hierarchy? |
| Visual appeal | In an unnamed comparison, which version would the intended reader choose, and why? |
| Originality | Is there one relevant, distinctive visual mechanism, not merely a different skin or copied motif? |
| Tone and fit | Does it suit the audience, subject and setting? |
| Spacing and composition | Check outer margins, collisions, caption linkage and grouping. |
| Density | What can be removed without losing meaning? |
| Content and data fidelity | Does the export preserve inputs, units, labels and uncertainty? Treat failures as blockers. |

## Optional probes

- Use the local contact-sheet tool with one or several authorized screenshot
  paths: `python3 scripts/perception.py before.png after.png -o probes.html`.
  Open the offline HTML file to compare the original, heavy blur (about 2.5% of the shorter fitted side),
  grayscale, and 160px thumbnail side by side. These are transformations,
  not attention predictions. Blur tests big shapes, grayscale tests tonal
  hierarchy, and thumbnail tests what survives loss of detail. Use actual
  phone/print proofs as well; thumbnails cannot validate text size.
- Crop to the real first viewport if the work scrolls. Temporarily remove or
  mute the suspected distraction, then compare against the original without
  changing anything else. Use separate, labeled originals and variants.
- Optional [DeepGaze IIE](https://github.com/matthias-k/DeepGaze): estimate
  free-viewing fixation density. Predefine target/decoy regions and compare
  the same viewport, center bias and settings across variants; report region
  density only as a model prediction. Not a forecast for a particular reader
  or a reading/comprehension/aesthetic score.
- Optional [Meta TRIBE v2 demo](https://aidemos.atmeta.com/tribev2/) /
  [Colab](https://colab.research.google.com/github/facebookresearch/tribev2/blob/main/tribe_demo.ipynb).
  Predicts cortical fMRI responses for an average subject to naturalistic
  stimuli, not fixations or liking. Keep results separate from the design
  score; still layouts can only be an exploratory, unvalidated probe.
  Verify current terms, use only public or explicitly authorized stimuli in
  cloud tools, and be aware the published weights are CC BY-NC 4.0.
- Real people: show one unmarked version briefly at intended size, hide it,
  ask what they saw first and what it was about; then show the full version and
  give them a task. Counterbalance order and blind authorship. Self-reported
  first notice is not eye tracking. Report actual counts without generalizing
  from a handful of people. Don't recruit or send files without authorization.

Keep a record per criterion: intended effect, test evidence, observed change
against baseline, and keep/fix/unknown. Fix the largest observed issue and
repeat that probe. Do not combine numerical fidelity, subjective taste,
fixation estimates, and fMRI into one score. The human chooses and approves.
