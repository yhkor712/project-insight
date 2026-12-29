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
      "file": "diagrams/architecture.mmd",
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

Write diagrams as Mermaid source in `diagrams/*.mmd`. The report renders them offline with its own colours, fonts and spacing. Do not install Mermaid or export pictures. SVG with a viewBox, or PNG, remains supported only for what Mermaid cannot express and for existing diagrams.

### Choose the type by the question

- `flowchart`: what are the parts and how does data or control move?
- `sequenceDiagram`: who calls whom, in what order?
- `stateDiagram-v2`: which states exist and what moves between them?
- `erDiagram`: which tables exist and how are they related? Show keys and the few columns that matter, with cardinality.

### Work in two levels

An overview says which parts exist. It is not enough on its own: most of the value is in the second level, which opens one part and shows how it really works.

- **Overview (1 to 4 diagrams):** overall data flow, plus whichever of deployment, main sequence and table relations the project really has.
- **Detail (one or more per important part):** on a full analysis, cover the 2 to 4 parts that carry the core behavior or the most risk. When the user asks to go deeper into a part, add or extend only that part's detail diagrams.
- Link them: set `"diagram": "diagrams/alerts-inside.mmd"` on the overview node. The report then offers "看內部細節" and a way back. A diagram linked this way is listed as a detail.

A detail diagram must tell the reader something the overview cannot. Include, as the code supports:

- real function, class, topic, endpoint or table names, and the actual values in conditions (`hits == 3`, `timeout 5s`), not paraphrases such as "check data";
- every branch, including rejection, timeout, retry and failure, and where each one ends;
- state that is kept, where it lives (memory, database, file) and what is lost on restart;
- concurrency: threads, queues, locks, callbacks and timers, when present.

Useful detail views, choose only those the code justifies: internal flow with decisions, call sequence including the failure path (`alt`, `loop`), connection or device lifecycle as states, message topics or API routes with publisher and subscriber, startup and shutdown order, permission checks along a request. Read the function bodies before drawing; if a branch was not read, leave it out and say so in the description.

### Keep each one readable

- One question per diagram; its title states the subject. Aim for 5 to 9 nodes and never exceed 12 in an overview or 16 in a detail diagram. Split larger topics into an overview plus one diagram per part.
- `flowchart LR` for a chain of up to 4 steps, otherwise `flowchart TB`.
- Node text: a name of 2 to 8 characters, then optionally `<br/>` and one short detail such as the technology. Put explanations in `nodes`, not in the box.
- Label an arrow only with a condition or the data carried, in a few words. Avoid crossing and two-way arrows.
- Use short stable ASCII ids (`W`, `alerts`) with labels in the report language. Quote labels with special characters: `A("a (b)")`.
- Rounded nodes `A(名稱)` throughout. Use a diamond `C{條件?}` only for a decision, with a label on every exit, and `subgraph` only for a real boundary such as a machine, container or process.
- In sequence diagrams, prefer `Note over X:` to self-calls for a remark; notes appear in yellow, so keep them for things to watch.

### Meaning through class, not colour

Never write `classDef`, `style`, `linkStyle`, `click`, frontmatter or `%{init}%`; the builder rejects them. Use only:

- `:::main` the core part, at most one per flowchart
- `:::ext` outside this project
- `:::warn` unverified or conflicting
- a dotted arrow `-.->` for a link that is not verified

```mermaid
flowchart TB
  S(感測器):::ext --> I(感測器接入<br/>MQTT)
  I --> W(資料寫入<br/>PostgreSQL):::main
  W --> A(告警規則)
  A -- 連續三次超標 --> M(寄信通知)
  A -. 尚未核對 .-> F(閥門端程式):::warn
```

### Explain the nodes

A flowchart entry should carry a `nodes` object so a reader can click a box for detail. Keys are node ids from the `.mmd` file; cover every node that has something to say:

```json
{
  "title": "整體資料流",
  "file": "diagrams/flow.mmd",
  "description": "讀數如何從感測器走到告警。",
  "status": "fact",
  "evidence": ["storage/writer.py:73"],
  "nodes": {
    "A": {
      "title": "告警規則",
      "description": "說明它負責什麼、關鍵條件、失敗時會怎樣。",
      "evidence": ["alerts/engine.py:41-47"]
    }
  }
}
```

Each needs `title`, `description` and an `evidence` array, which may be empty only when nothing in the source supports it; then say so in the description. `diagram` is optional and names the detail diagram for that node. The builder checks ids, links and fields but cannot check Mermaid grammar. Re-read each file for unbalanced brackets and unquoted special characters; a broken diagram shows an error in the report.

### When SVG is necessary

No background, scripts, links, animation, foreignObject or external resources. Boxes `rx="16"` fill `#e1e5ea`, text `#2a2d31`; at most one emphasized box, fill `#394253` with white text; uncertain items fill `#fff1cc`, text `#6b4a00`. Lines `#999faa`, width 2, round caps, curved bends. Names 16px weight 600, details 14px, system fonts, about 900 units wide. Never reference paths outside the report directory.

## Notes

Append dated entries, for example:

```markdown
## 2026-12-29 — Design decision
- User intends a user to belong to multiple organizations.
- Implementation still needs verification.
```

Notes render as escaped text, with headings, bullets, `**bold**` and backtick code. No arbitrary HTML. Start each entry with a dated heading as above: the report lists dated entries newest first, while the file itself stays append-only. Each distinct build publishes a new snapshot containing the model, referenced diagrams and notes. Earlier snapshots remain independent of overwritten current diagrams. The report history tab allows browsing any snapshot; identical builds are deduplicated.

## Git changes since the previous analysis (v0.2.0)

The optional top-level array `iterations` belongs to the newly analyzed interval only. Each item must contain:

- `title` and `description`, both nonempty strings. Explain what changed, its impact and current state. Use the same language as the report.
- `commits`, a nonempty array of the actual full lowercase Git commit IDs within the interval, in logical order. Include the revert and original when both are in range.
- `outcome`, one of `active`, `reverted`, `superseded`, `unclear`. Distinguish net state from intermediate effects. Verify behavior using source and patches.
- `evidence`, nonempty strings in an array, e.g. commit-prefixed path and symbol names for historical patches, plus file and line references in the current tree.

Keep the entries short and ordered by the sequence of changes. For comparison gaps or no commits use an empty array. For no meaningful behavior changes describe maintenance impact or explain the omission in scope. For record-only updates keep existing entries exactly as they were. Never put generated Git metadata in project.json. The builder computes that from the local worktree plus the latest published snapshot, and stores it with that snapshot. An analysis timestamp must change when revising content or diagrams.
