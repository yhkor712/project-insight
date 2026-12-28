# Project model format (v1)

Write UTF-8 JSON. Use all top-level keys shown below. Arrays may be empty if irrelevant; explain omissions and uncertainty in findings/scope. All displayed strings are plain text. Descriptions should be succinct and specific. Files are relevant inspected paths, not necessarily a full directory inventory. Evidence strings are exact root-relative paths plus line ranges where applicable (or dated notes/documents for intent). Verify references against the working tree. Do not copy credentials, raw code, raw logs or secret values.

```json
{
  "schema_version": 1,
  "name": "Example Project",
  "summary": "Describe the actual project in plain language.",
  "analysis": {
    "timestamp": "2026-12-29T09:00:00+08:00",
    "agent": "Claude Code",
    "commit": null,
    "dirty": null,
    "scope": "Describe inspected files/modules, what was excluded, and whether analysis is partial."
  },
  "tech_stack": ["Python", "TCP"],
  "findings": [
    {
      "title": "Service responsibility",
      "description": "Explain the implementation and its limitations.",
      "status": "fact",
      "evidence": ["src/server.py:12-42"]
    },
    {
      "title": "Reconnection behavior",
      "description": "Not verified in the inspected scope.",
      "status": "unknown",
      "evidence": []
    }
  ],
  "diagrams": [
    {
      "title": "System overview",
      "file": "diagrams/architecture.svg",
      "description": "Explain the nodes, arrows and what they mean.",
      "status": "fact",
      "evidence": ["src/server.py:12-42"]
    }
  ],
  "files": [
    {
      "path": "src/server.py",
      "purpose": "Main service entry point.",
      "evidence": ["src/server.py:12-42"]
    }
  ]
}
```

The example is fictional. Never reproduce its paths as facts in another project's report.

## Status values

- fact: source-supported implementation, requires at least one evidence reference
- intent: desired design (not necessarily implemented)
- inference: plausible interpretation, not verified
- unknown: insufficient evidence
- conflict: discrepancy; requires evidence for implementation and a description of intended behavior

Use a diagram-level status that accurately conveys limitations. If elements have different certainty, label them within the diagram and explain in its description. Fact diagrams require code references.

`analysis.timestamp` is the actual analysis time, ISO 8601 with timezone. `commit` is a full commit hash or null; dirty is true, false or null. Set dirty to null if Git isn't available. To collect data without including reports, use e.g. `git -C <root> rev-parse HEAD` and `git -C <root> status --porcelain -- . ':(exclude).project-insight'`. If a repository has no commits, use null commit and reflect status if known. Report working tree coverage clearly.

## Diagram assets

Use SVG with a viewBox or PNG. Use readable text, clear arrowheads, labelled lines and a sensible visual order. For ER relationships show cardinality, for sequences indicate participants and order, and for workflows show branches and outcomes. Prefer multiple small files to a tangled overview. Avoid external fonts/resources, HTML in SVG (foreignObject), scripts, links, animation, remote images or external URLs. Use built-in system fonts. Store assets under diagrams/; never reference paths outside the report directory. The builder treats SVG as an image and embeds it, rather than running SVG as markup.

## Notes

Append dated entries, for example:

```markdown
## 2026-12-29 — Design decision
- User intends a user to belong to multiple organizations.
- Implementation still needs verification.
```

Notes render as escaped text, with simple heading/bullet formatting. No arbitrary HTML. Each distinct build publishes a new snapshot containing the model, referenced diagrams and notes. Earlier snapshots remain independent of overwritten current diagrams. The report history tab allows browsing any snapshot; identical builds are deduplicated.

## Git changes since the previous analysis (v0.2.0)

The optional top-level array `iterations` belongs to the newly analyzed interval only. Each item must contain:

- `title` and `description`, both nonempty strings. Explain what changed, its impact and current state. Use the same language as the report.
- `commits`, a nonempty array of the actual full lowercase Git commit IDs within the interval, in logical order. Include the revert and original when both are in range.
- `outcome`, one of `active`, `reverted`, `superseded`, `unclear`. Distinguish net state from intermediate effects. Verify behavior using source and patches.
- `evidence`, nonempty strings in an array, e.g. commit-prefixed path and symbol names for historical patches, plus file and line references in the current tree.

Keep the entries short and ordered by the sequence of changes. For comparison gaps or no commits use an empty array. For no meaningful behavior changes describe maintenance impact or explain the omission in scope. For record-only updates keep existing entries exactly as they were. Never put generated Git metadata in project.json. The builder computes that from the local worktree plus the latest published snapshot, and stores it with that snapshot. An analysis timestamp must change when revising content or diagrams.
