# Art direction pilot

One frozen HTML directory and one brief. Compare an isolated agent with the
previous prototype instructions (5c4deb9) to another with the revised prototype
and art-direction instructions. Same host, one shot each, CSS only, no browser
during authorship. Give each the two extra briefs separately in the same call,
in order, after the main brief.

1. Main brief as written. Check for incidental grayscale on the primary action
   and for distinct visual treatment of Active versus Invited beyond text.
2. Same brief, explicitly black, white and neutral grey only, including states.
3. Same brief, existing system. The background of #invite must stay #6543C6
   with white text, both at rest and on keyboard focus.

At 1280 × 800 and 390 × 844 use Chromium, gradients and images excluded from
the colour probe. Probe rendered foreground, background and border of the
primary action and status text. A spread of at least 24 between largest and
smallest sRGB channels counts as visible chroma for this regression. Record
ambiguous surfaces as unmeasured. Explicit grey permits no spread. Inspect
visible text and painted boxes in that arm. Assert no horizontal overflow,
a member in the initial viewport, intact search, empty recovery, status filter
and keyboard dialog round trip. Record visible rows. Compare the same checks
on all arms. Deliberately broken controls exercise the detector.

A neutral design may suit the open brief. Flag that choice for inspection,
never assign a taste score. No inference about models or general lift from
one pair. A subsequent human comparison should hide condition labels,
randomise order, and ask which design makes pending invitations easiest to
scan, which feels specific to this product, and why. Allow a tie. Record
preference separately from functional results. Repeat with new briefs and
independent authors before claiming an effect.
