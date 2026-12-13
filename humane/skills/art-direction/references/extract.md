# Reference extraction

> Study these references. Give me a principle I can reuse, show where it
> breaks and implement it for our programme.

1. **Locate the evidence.** Follow [Finding references](finding-references.md).
   Give each source a short ID, filename or URL, and region or timestamp.
   Describe a visible relationship before interpreting it. Label measured
   source values, visual estimates and new choices separately. A screenshot
   cannot reveal original tokens, breakpoints or behaviour. If no source is
   visible, request one and label any independent ideas as proposals.
2. **Infer the principle.** Explain what the relationship might accomplish
   and why. For several references, attribute each idea to its sources.
   Show where they agree or conflict. Keep incompatible approaches as
   alternatives and say which task favours each. One example supports a
   hypothesis, not a universal convention.
3. **Write a repeatable rule.** Specify when to use it, the operation,
   what stays invariant, when to avoid it and an observable check. Preserve
   the target's content and identity. Leave behind unrelated decoration.
4. **Demonstrate the transfer.** For each retained rule give an applied
   example and a boundary case. Use the target stack and real content when
   available. Otherwise supply a small standalone HTML/CSS example with
   labelled sample data. Include runnable code by default. Keep examples
   isolated unless the user asks for integration.
5. **Express the values.** Map each tunable role to an existing token or
   a scoped candidate with value, unit, rationale and source ID. Call out
   conflicts. Keep relationships such as ordering in code. If there are no
   reusable values, say why. For requested token files use `design-tokens`
   to author, validate and export a separate draft, preserving the shared
   system until adoption is requested. Show where the code consumes it.
6. **Test the rule.** Compare with the baseline, change the content or
   viewport and check the invariant. Report what held, what failed and what
   remains unverified. Distinguish a working render from proof of user benefit.

## Worked transfer

Open the [local example](../assets/overview.html). R1 is the constructed
departure board in the study. Its departure times share a leading edge.
The proposed principle is that a recurring decision deserves a stable
position. For a time-first programme align all starts before flexible
titles. Preserve the edge when a title wraps. For a subject-first catalogue
let titles lead instead. Leave the station codes behind.

The [draft tokens](../assets/programme.tokens.json) set the gap between
time and title and the vertical inset for each row. Both are proposed for
this example, independent of R1's dimensions. The grid sizes the column
from content. Try the long title and inspect the CSS in the study.
