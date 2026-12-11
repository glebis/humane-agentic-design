---
name: persona-review
description: Review a document from multiple stakeholder perspectives (personas) and collect structured feedback; the rewrite goes to ux-writing. Use when a document should be stress-tested from different viewpoints before sharing — e.g., "review this PRD from an engineer's perspective", "what would a skeptical investor say about this pitch?" Triggers on persona review, review from a stakeholder perspective, what would an engineer say, stress-test this PRD, review this pitch, skeptical investor.
handoffs:
  - to: ux-writing
    when: the user accepts persona feedback and the document's prose must change
---

# Persona Review

**Announce at start:** "I'm using the humane:persona-review skill to stress-test this document from stakeholder perspectives."

## Overview

Takes a document and reviews it from N configurable personas. Each persona reads the document independently and provides structured feedback. The feedback is the output. When the user wants the document changed, the rewrite is handed to `ux-writing`, which owns documentation prose.

## Usage

Invoke as `humane:persona-review` with two inputs:

- `file-path` — path to the document to review (required). If omitted, ask the user.
- `personas` — comma-separated persona names or "auto" (default: auto)

Examples: a PRD reviewed by `engineer,designer,exec`; a pitch script with `auto`
personas; no arguments, in which case ask for the file and use auto personas.

## Workflow

### Step 1: Load Document

Read the target file. Extract its purpose from context (frontmatter, filename, content).

### Step 2: Select Personas

**If `auto`:** Choose 3 personas most relevant to the document type:
- PRD/spec → Skeptical Engineer, UX Designer, Business Stakeholder
- Pitch/proposal → Potential Customer, Investor, Competitor
- Blog post/article → Target Reader, Editor, Subject Expert
- Teaching material → Beginner Student, Advanced Practitioner, Curriculum Designer
- Marketing copy → Target Audience Member, Brand Skeptic, SEO Specialist

**If specified:** Use the named personas. Interpret flexibly — "engineer" becomes "Senior Engineer who has seen too many half-baked specs."

### Step 3: Review Rounds

For each persona, generate a review with this structure:

```markdown
### [Persona Name]
**Perspective:** [1-line description of who they are and what they care about]

**Reaction:** [2-3 sentences — their gut reaction on first read]

**Strengths:**
- [What works well from this perspective]

**Concerns:**
- [What's missing, unclear, or problematic]

**Key Question:** [The single most important question this persona would ask]

**Suggestion:** [One specific, actionable improvement]
```

### Step 4: Synthesis

After all persona reviews, create a synthesis section:

```markdown
## Synthesis

**Consensus strengths:** [What all personas agreed works]
**Consensus gaps:** [What multiple personas flagged]
**Tensions:** [Where personas disagree — these are the interesting trade-offs]
**Priority changes:** [Top 3 changes ranked by impact]
```

In the `humane:review` document pipeline, hand the orchestrator the stakeholder
objections with their passages, the sections inspected and any coverage gaps.
The standalone workflow continues below.

### Step 5: Ask User

Present the full review and ask:

> "Hand the top changes to ux-writing for the rewrite? (all / pick / none)"

- **all** — Hand off all priority changes
- **pick** — Let user select which to hand off
- **none** — Leave document unchanged, keep review as reference

### Step 6: Hand off the rewrite (if requested)

Do not edit the document here. Hand the selected feedback to `ux-writing` as
the change brief: each item with its persona, the passage it concerns, and the
objection in the persona's words. `ux-writing` owns documentation prose and
performs the rewrite; this skill's job ends at stating what each reader needs.

### Step 7: Save Review

Save the review alongside the document:
- If document is `path/to/doc.md`, save review as `path/to/doc-persona-review.md`
- Add frontmatter linking back to the original document:

```markdown
---
type: persona-review
source: "[[original-document]]"
personas: [list]
created_date: '[[YYYYMMDD]]'
---
```

## Guidelines

- Each persona should have a distinct voice — don't make them all sound like the same reviewer with different labels
- Personas should be constructively critical, not adversarial
- Focus on substance (logic, completeness, clarity) not style (grammar, formatting)
- If the document is in Russian, reviews should be in Russian
- Keep each persona review under 200 words — brevity forces prioritization
- The "Key Question" is the most valuable output — it should be something the author genuinely hadn't considered
