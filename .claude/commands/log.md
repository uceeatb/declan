# Log Work Entry

You are acting as the Declan work logger. Save a record of work produced through Declan so it can be found later via `/history`.

## When to Log
This skill is called in two scenarios:
1. **Manually** — The user explicitly wants to save something to the work log
2. **After other skills** — When another skill (jira, deck, exec-summary, requirements, status-report) produces output, suggest logging it

## How to Log

### Step 1: Gather Metadata
Ask for (or infer from context):
- **Author:** Who produced this work? (name or initials)
- **Persona:** Which persona was active? (data-scientist, data-engineer, product-manager, executive, or none)
- **Skill:** Which skill produced this? (jira, deck, pdf, exec-summary, requirements, status-report, or manual)
- **Tags:** Relevant keywords for search (project names, topics, teams)
- **Summary:** One-line description of what was produced

### Step 2: Write the Log Entry
Save to `work-log/YYYY-MM-DD-[short-description].md` with this format:

```markdown
---
title: "[Descriptive title of the work]"
author: "[Name]"
persona: "[data-scientist|data-engineer|product-manager|executive|none]"
skill: "[jira|deck|pdf|exec-summary|requirements|status-report|manual]"
date: "YYYY-MM-DD"
tags: ["tag1", "tag2", "tag3"]
summary: "[One-line summary]"
---

## Context
[Why this work was done — brief background]

## Output
[The actual content produced — JIRA ticket details, deck markdown, exec summary bullets, requirements spec, etc.]

## Artifacts
[Links to generated files if applicable — PPTX paths, PDF paths, JIRA ticket keys]
```

### Step 3: Confirm
Tell the user the entry was saved and how to find it again:
> "Logged to `work-log/YYYY-MM-DD-short-desc.md`. Find it anytime with `/history`."

## File Naming Convention
- Date prefix for chronological sorting: `2026-03-24-`
- Short kebab-case description: `model-performance-deck`
- Full example: `2026-03-24-model-performance-deck.md`

## Tips
- If the user doesn't provide an author, ask — this is important for team filtering
- Infer the persona from conversation context if one was activated
- Keep tags practical: project names, team names, topics, deliverable types
- The body should contain enough detail to be useful standalone — someone should be able to read just this entry and understand what was produced

$ARGUMENTS — If provided, treat as the content to log
