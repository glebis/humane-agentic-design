# Output formats

The JSON record and the terminal ASCII table. The markdown table in `SKILL.md` is always produced; these are on request.

## JSON structure (produced on request or when saving to `<corpus_root>/<slug>/`)

```json
{
  "project": "slug",
  "dimensions": [
    {
      "label": "Provider dependency",
      "before": {
        "state": "I check my API dashboard with dread...",
        "valence": null,
        "quadrant": "feel",
        "somatic": "chest tightness",
        "source": "switch_forces.push · q3"
      },
      "after": {
        "state": "I glance at costs once a week, casually",
        "valence": null,
        "quadrant": "do",
        "somatic": null,
        "source": "no evidence"
      }
    }
  ],
  "status": "hypothesis",
  "source_jtbd": "~/jtbd/crisis-survival-mode/jtbd.json",
  "sharpening_notes": ["removed 'mental model' dimension — too abstract"]
}
```

## ASCII table (terminal-friendly output)

Always produce a clean ASCII table alongside markdown. Useful for pasting into slides, terminals, social posts:

```
┌─────────────────────┬──────────────────────────────────┬──────────────────────────────────┐
│ DIMENSION           │ BEFORE                           │ AFTER                            │
├─────────────────────┼──────────────────────────────────┼──────────────────────────────────┤
│ Provider dependency │ "What if they ban my country     │ "Even if they do, I'm covered"   │
│                     │  next week?"                     │                                  │
├─────────────────────┼──────────────────────────────────┼──────────────────────────────────┤
│ Cost awareness      │ I pay $15/M tokens for tasks     │ I route 80% of work to $0.10/M   │
│                     │ that need $0.10/M                │ models — same quality             │
└─────────────────────┴──────────────────────────────────┴──────────────────────────────────┘
```

Column widths auto-fit content. Max 34 chars per cell, wrap with indentation.
