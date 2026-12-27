# Spacing and balance

Run this pass in every visual critique, and again on your own composition
before handing it over. Look at the empty areas first, then at the objects.
Every gap says something about what belongs together, so ask what each large
one is saying.

Inspect the whole page once and then each section at its target width. A
layout that holds in the first viewport can fall apart where a short text sits
beside a tall picture. Repeat at every requested width, because floats, sticky
columns and wrapped titles change the gaps.

## What to check

| Check | Look for | Usual correction |
| --- | --- | --- |
| Holes | One column ends and its neighbour runs on, leaving a blank area that reads as missing content | Let the next section flow beside the tall item, reduce or crop the item, move it to a full-width row, or move content into the gap |
| Starting lines | Neighbours that start almost level, or a supporting picture that starts level with or above the title and competes with it | Give the title its own row, or start the picture at the paragraph it supports. Align to a line the reader can see |
| Grouping | A heading as close to the previous section as to its own text, or a caption that floats between two pictures | Make the gap inside a group clearly smaller than the gap around it |
| Rhythm | Equal relationships with different gaps, or many gap sizes with no pattern | Reuse the project's spacing steps, giving the same relationship the same gap |
| Outer margins | Content nearer one edge without a reason, or margins narrower than the gaps inside the page | Restore a shared edge. Keep outer margins at least as generous as the column gap |
| Padding | Text crowding its container, uneven insets, or nested boxes that each add space | Set insets from the text size, correct them by eye, and remove containers that only add space |
| Balance | Weight collecting on one side or at the top with nothing answering it | Move or resize one mass, or make the open space clearly intentional |
| Edges | Several left or right edges a few pixels apart | Merge near-misses onto one edge, or separate them enough to look chosen |

## Measure what the eye sees

Element boxes include line height and side bearings, so two boxes with equal
tops can look misaligned. Compare a picture's edge with the top of the capitals
or the x-height, and compare a caption with the picture's visible edge.
In a browser, read the boxes with `getBoundingClientRect()` and then check the
letters in a screenshot. In a still image, measure pixels and say so. If the
image scale is unknown, report ratios instead of CSS values.

For a hole, give its height as a share of the section and name what ends above
it and what continues beside it. As a prompt to look closer, use a blank run
taller than about a third of the section or of the viewport. It is a heuristic,
so a smaller hole can still be a defect and a larger opening can be right.

## Decide whether the space is doing work

Empty space earns its place when it isolates the first read, separates chapters
or sets a pace that repeats. Name that job and keep it. Report a defect when
the space separates things that belong together, suggests that content failed
to load, or pulls attention from the intended first read. Unequal space is
welcome when it looks chosen. The symmetry check in
[Visual critique](critique.md) applies here too.

Use Major when spacing misdirects the first read, breaks a group or leaves a
hole that interrupts reading. Use Minor when the loss is local. One cause, such
as a missing spacing step, is one finding with every location listed.

Give each finding a concrete move and a pass condition. "Add breathing room" is
too vague to apply or recheck. "Start the photograph at the first line of the
opening paragraph; at desktop width its top edge sits below the title" can be
checked. After the move, look at the neighbouring gaps again, since closing one
hole often opens another. On a narrow screen, confirm the reading order and
that column offsets are gone.

Tap-target size belongs to `layout-rules`, and turning a repeated gap into a
shared token belongs to `design-tokens`.

## Example findings

From screenshots of an illustrated research report at desktop width. Pixel
values are image pixels.

| Severity | Location | Before | After | Why |
| --- | --- | --- | --- | --- |
| Major | Opening, photograph beside the title | The photograph starts 47 px above the title's capitals, so the two compete and their tops nearly align | Start the photograph at the first line of the opening paragraph, below the title | The title gets the first read and the picture joins the text it supports. The picture ends lower on the page. |
| Major | Section with a tall manuscript picture in the margin | The text ends and about 58% of the section's height stays blank beside the picture and its caption | Let the next section begin in the main column while the picture continues beside it | Reading carries on without a gap that looks like missing content. The picture then spans two sections, so its caption must identify it on its own. |

Recheck the opening with a longer title, and the second section with shorter
text. Other widths are **Not verified** from these images.
