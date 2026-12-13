# Member directory pilot · 12 December 2026

Two independent Codex sessions each received the same [brief](brief.md)
and [markup](directory.html) and produced three stylesheets in a single
pass. One session had the prototype skill from 5c4deb9. The other had the
revised prototype and the new art-direction skill. Both received the
[monochrome and locked-colour instructions](PREREGISTERED.md) in the same
message as the open brief. Neither session ran the browser.

| Observation | Previous prototype | Revised prototype with art direction |
| --- | --- | --- |
| Open brief, primary fill | #222222 | #005E61 |
| Open brief, pending invitations | Grey wash and dark badges | Peach wash and dark orange lettering |
| Wide composition | Filters across the top | Filters beside the results |
| Open and monochrome CSS | Byte-identical | Different |
| Explicitly monochrome | Passed sampled states | Passed sampled states |
| Locked purple with white text | Preserved at rest and focus | Preserved at rest and focus |
| Complete rows at both widths | 6 | 6 |
| Browser cases passed | 6 of 6 | 6 of 6 |

Chrome 159.0.8154.58 ran [the check](check.py) on both sets. Search, empty
recovery, filtering, keyboard dialog operation and horizontal fit passed.
A repeated fragment at the bottom of both first desktop captures prompted
a DOM inspection. Each had one header. A second capture with GPU rendering
disabled removed the artefact. The complete rerun returned the same results.

The earlier author explicitly cited the no-token default. The paired change
is consistent with that explanation, but it combines a routing change and a
new skill. The trial cannot isolate their effects. The new design also used
a familiar combination of cream, serif type and a warm accent. This suggests
a separate question about visual range. Both authors used a rail to identify
pending members. Neither had the layout checklist.

Only the open brief's primary action was assessed for chroma. The monochrome
check samples CSS text, background, border and outline properties on visible
elements in five states. Pseudo-elements, browser-native artwork, hover,
composited pixels and contrast compliance are outside this check. Phone
dimensions are simulated. No human preference, speed or task success was
measured. This pilot does not test automatic skill discovery or an installed
plugin.

A follow-up should compare a revised prototype alone with the revised
prototype plus art direction. Add a reference-led arm, a dark product with
an existing identity and a landing page. Keep equal briefs and budgets,
vary seeds, and record independent human preference alongside task errors.
