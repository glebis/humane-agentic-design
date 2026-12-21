---
name: photo-direction
description: Choose what kind of photography a design needs, build a photo reference board, write a shoot or sourcing brief, select from an existing set, direct a crop and treatment, or write a model-ready prompt for photo generation. Use when a design depends on a photograph or you need to choose between frames. Triggers on photo direction, contact sheet, shoot brief, stock photo selection, portrait crop, photographic treatment, подбор фотографии, кадрирование.
accepts:
  - from: art-direction
handoffs:
  - to: art-direction
    when: the selected frame needs to be composed with type and other elements in context
---

# Photo direction

**Announce at start:** "I'm using the humane:photo-direction skill to choose and brief photography for this design."

Start with the image's job, not its look. What must it make the reader see, feel or understand? What should the image not compete with? If the layout does not need a photograph, say so.

| Job | Starting point | Pick it when |
| --- | --- | --- |
| Introduce a person | Portrait, environmental or studio | Individual presence is the point; context or a direct gaze earns its place |
| Show what happened | Documentary or process photo | An actual gesture, object or scene can establish something the caption cannot |
| Clarify an object | Product photograph or real screenshot | Shape, material or interface details must be accurate |
| Support copy quietly | Background, abstract detail or texture | The headline should lead; reserve low-detail space where text sits |
| Make a visual argument | Experimental photography | A silhouette, multiple exposure or unusual crop expresses the idea rather than merely decorating it |

## Source and select

- Agree on intended media and audience, available material, and budget for sourcing or shooting. Distinguish existing photographs, a new shoot, stock, and synthetic images. Never pass a staged or generated image off as evidence of a real person or event.
- Make 2–3 reference cards when direction is open. Each card names the work or photographer when known, links to the original when verified, and says what to take and what to leave. Examples of useful starting gestures: Rineke Dijkstra for an unforced direct gaze against a quiet setting; William Eggleston for color and a small clue about place; Wolfgang Tillmans for paper folds made visible by light; László Moholy-Nagy for an object revealed by a photogram silhouette. Turn a reference into an instruction, not a style imitation: “Light the fold from the side; leave the top third quiet for type.”
- When the user requests exploration, show the shortlist or board before committing to a direction; the user decides unless they delegate. For an existing set, identify frames by filename. Show a contact sheet when possible and explain which frame leads, which could substitute and why others fail. If only one frame fits, say so. If you cannot inspect the images, request previews and defer selection.
- Record the source, permitted uses, credit, releases and cost for each candidate. Keep visual preference separate from permission to publish. If rights are unknown, flag the frame for clearance and offer a cleared alternative when available.
- For a shoot, specify the subject, action, light, framing, required crops and delivery formats. For sourcing, turn those constraints into search terms and acceptance checks. Return the chosen frame to `art-direction` when the layout needs work.

## Write a generation brief

When the user wants synthetic photography, deliver a copy-ready prompt for
their selected model and only the settings its current interface actually
supports. If the model or interface is unspecified, return the portable prompt
without inventing flags; label unsupported or unverified controls as such.

Keep the brief to five fields:

1. **Purpose and format**: placement, aspect ratio, and intended crop.
2. **Subject and scene**: what is in frame and what must be accurate.
3. **Composition and light**: point of view, framing, light or material,
   plus precise space for type if needed.
4. **Keep and avoid**: the reference gesture, fixed details, and concrete
   exclusions. Write exclusions in the text unless a negative-prompt field is
   supported. Ask for approved reference assets only when needed.
5. **Acceptance**: two or three visible checks at target size. For variants,
   keep the brief fixed and vary one choice, such as light direction.

Example prompt: “Horizontal 3:2 editorial photograph, close-up of uncoated
paper with one deep fold on the right, lit from the left with soft raking
daylight. Keep the left third matte, clean and nearly uniform for overlaid type.
Warm neutral palette; visible paper fibers; no lettering, logos, or glossy
highlights.” Accept only if the fold reads at thumbnail size and a real headline
can sit on the quiet area. Set 3:2 in the model UI if offered; otherwise check
that a 3:2 crop preserves both. A request to write this brief does not launch a
generation or upload reference images.

## Treat and deliver

Preserve the original. Make separate crop, tone, or color proofs when comparing; change one of those at a time. Test the tightest requested crop as well as the hero crop: protect the subject, negative space and text legibility. Respect edit restrictions. If a landscape frame loses the subject in a portrait slot, propose a second frame or a layout change. Mark up a local proof instead of uploading private work for reference or similarity search without authorization.

Deliver the image job in one line; the chosen reference gesture; a one-paragraph shoot or sourcing brief, or chosen frame and alternate; and what must survive each crop. For a workshop photo intended to show the experience, for example, favor a real frame where a participant's work is legible over a generic face on a call.
