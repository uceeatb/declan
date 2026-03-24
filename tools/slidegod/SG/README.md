# SlideGod

Markdown-to-PowerPoint converter with Chubb brand styling. Write your presentation in a simple `.md` file and SlideGod generates a fully branded `.pptx` (and optional PDF).

## Features

- **Markdown-first authoring** - titles, bullets, bold/italic, speaker notes
- **Rich slide types** - content, tables, images, flowcharts, multi-column cards
- **Template layout picker** - use any layout from the Chubb template on any slide via `<!-- layout: ... -->`
- **Chubb brand template** - colors, fonts, logos, and 150+ SVG icons baked in
- **Flowchart engine** - inline (`A -> B -> C`) or detailed Visio-style boxes with sub-items, decision diamonds, and elbow-routed arrows
- **Card layouts** - consulting-style multi-column cards with icons, color headers, and chevron connectors
- **PDF export** - via PowerPoint COM automation or LibreOffice headless fallback

## Quick start

```bash
# Create a virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt

# Run the interactive CLI
python -m slide_god
```

Drop your `.md` files in `input/`. The CLI lists them for quick selection and writes generated files to `output/`.

## Markdown syntax

### Front matter (YAML)

```yaml
---
title: My Presentation
subtitle: Optional subtitle
author: Jane Doe
date: 2025-06-15
layout: TITLE PLAIN 01
---
```

| Field | Required | Description |
|-------|----------|-------------|
| `title` | Yes | Presentation title (fills placeholder 0) |
| `subtitle` | No | Subtitle text (fills placeholder 1) |
| `author` | No | Author name (shown in footer area) |
| `date` | No | Date string (shown in footer area) |
| `layout` | No | Template layout for the cover slide |

Adding `layout:` generates a **branded cover/title slide** using that template layout. Without it, no cover slide is created and the deck starts directly with your content slides. See [Available template layouts](#available-template-layouts) for the full list of layout names you can use.

### Slide separator

Slides are separated by `---` on its own line.

### Slide types

By default every slide renders as a plain content slide. The slide type is auto-detected from the markdown content:

| Type | Trigger | Example |
|------|---------|---------|
| Content | `# Title` or `## Title` + paragraphs/bullets | `# Agenda\n- Item one\n- Item two` |
| Image | `![alt](path)` | `![diagram](img/arch.png)` |
| Table | Pipe-delimited rows | `\| Col A \| Col B \|` |
| Flowchart | `:::flow ... :::` | See below |
| Cards | `:::cards ... :::` | See below |

> **Note:** `## Heading` is treated as a regular content slide. To get a styled section divider, add `<!-- layout: DIVIDER 01 -->` to the slide.

### Template layouts

You can apply any Chubb template layout to any slide using an HTML comment directive:

```markdown
<!-- layout: LAYOUT NAME -->
```

#### Per-slide layout

Add the directive anywhere inside the slide content:

```markdown
<!-- layout: DIVIDER 01 -->
## Part 2: Deep Dive
This section covers the technical details.
```

#### Title/cover slide via front matter

Add `layout:` to the YAML front matter to generate a branded cover slide. The title, subtitle, author, and date fields are mapped into the template's placeholders:

```yaml
---
title: Q1 Risk Review
subtitle: Prepared for the Board
author: Jane Doe
date: 2025-06-15
layout: TITLE PLAIN 01
---
```

Common cover layouts: `TITLE PLAIN 01`-`07` (text only), `TITLE 01`-`07` (with image).

#### Available template layouts (63 layouts)

The Chubb 2025 template provides 63 layouts. Numbered variants share the same structure but differ in background styling:

| Variant | Background |
|---------|------------|
| **01** | Chubb Navy solid (`#000CBA`) |
| **02-07** | Gradient or pattern fills (various color schemes) |
| **08** | Light gray solid (`#F2F2F2`) |

##### Cover / Title slides

Use for the opening slide of your deck. Set via `layout:` in front matter.

| Layout | Description |
|--------|-------------|
| `TITLE 01` - `TITLE 07` | Cover with image placeholder, title, subtitle, and footer. Best for photo-driven covers. |
| `TITLE PLAIN 01` - `TITLE PLAIN 07` | Text-only cover with title, subtitle, and footer. Clean option when no cover image is needed. |

##### Section dividers

Use between major sections to create visual breaks. Set via `<!-- layout: DIVIDER 01 -->`.

| Layout | Description |
|--------|-------------|
| `DIVIDER 01` - `DIVIDER 07` | Full-bleed colored/gradient dividers with centered title and subtitle. |
| `DIVIDER IMAGE 02` | Divider with an image placeholder alongside the section title. White background. |

##### Content layouts

Standard body slides — title bar at top, content area below.

| Layout | Description |
|--------|-------------|
| `TITLE + CONTENT 01`, `02` | Title + single content area. White or gradient background. General-purpose workhorse layout. |
| `TITLE + CONTENT 08` | Same structure on a light gray (`#F2F2F2`) background. Use for visual contrast. |
| `2x COLUMNS 01` | Title + two side-by-side content columns. Good for comparisons or before/after. |
| `2x COLUMNS 08` | Two-column layout on light gray background. |
| `CONTENT + STATEMENT 01`, `02` | Content area on one side, a large pull-quote or statement callout on the other. |

##### Title only

Title bar with an empty canvas below — use when you need full control over shape placement.

| Layout | Description |
|--------|-------------|
| `TITLE ONLY 01` | Left-aligned title, white background. |
| `TITLE ONLY 01 CENTERED` | Centered title, white background. |
| `TITLE ONLY 02` | Left-aligned title, light gray background. |
| `TITLE ONLY 02 CENTERED` | Centered title, light gray background. |

##### Image + copy

Layouts that combine an image placeholder with a text area.

| Layout | Description |
|--------|-------------|
| `TITLE + THIRD IMAGE 01` | Left-aligned text with a right-third image column. |
| `TITLE + THIRD IMAGE 01 CENTERED` | Centered text with right-third image. |
| `TITLE + THIRD IMAGE 03` | Alternate image-text split. |
| `HALF IMAGE + COPY 01`, `02` | 50/50 split — half image, half text. Good for case studies or feature highlights. |

##### Statement / quote

Use for key takeaways, executive quotes, or single-message emphasis slides.

| Layout | Description |
|--------|-------------|
| `LARGE STATEMENT` | Full-width large-font statement with title. Maximum impact. |
| `SMALL STATEMENT` | Compact statement with supporting body text. |

##### Call-out

Highlight a specific metric, statistic, or key point alongside supporting content.

| Layout | Description |
|--------|-------------|
| `CALL OUT RIGHT 01` - `08` | Call-out box on the right, content on the left. 8 background variants. |
| `CALL OUT LEFT 01` - `08` | Call-out box on the left, content on the right. 8 background variants. |

##### Agenda

| Layout | Description |
|--------|-------------|
| `AGENDA` | Two body columns with a title. Use for meeting agendas or multi-track outlines. |

##### Blank

Use for fully custom slides — no placeholders except footer/slide number.

| Layout | Description |
|--------|-------------|
| `BLANK 01` | White background. SlideGod uses this internally for generated content slides. |
| `BLANK 02` | Light gray background (`#F2F2F2`). |

##### End / closing slides

Use for the last slide. Set via `<!-- layout: END SLIDE 01 -->`.

| Layout | Description |
|--------|-------------|
| `END SLIDE 01` | Chubb Navy closing slide with subtitle area. |
| `END SLIDE 02` | Gradient closing slide with subtitle area. |
| `END + CONTACT 01` | Navy closing slide with subtitle + 2 contact info placeholders. |
| `END + CONTACT 02` | Gradient closing slide with subtitle + 2 contact info placeholders. |

> Layout names are **case-sensitive** and must match the template exactly.

### Flowchart (inline)

```markdown
# Process Overview
:::flow
Step A -> Step B -> Step C
:::
```

### Flowchart (detailed / Visio-style)

```markdown
# Detailed Process
:::flow
file | Collect Input
  - Gather requirements
  - Review docs
->
gears | Process Data {#08ACC4}
  - Transform
  - Validate
:::
```

### Cards

```markdown
# Our Approach
:::cards
shield | Security {#F03C28}
- Threat modeling
- Penetration testing
---
globe | Compliance {#08ACC4}
- Regulatory audit
- Policy updates
:::
```

### Inline formatting

- `**bold**`, `*italic*`, `***bold-italic***`
- Speaker notes: `<!-- notes: These are my notes -->`
- Template layout: `<!-- layout: DIVIDER 01 -->`

## Tips for a great deck

### What to provide

When writing your markdown, think about these elements for the best results:

| Element | What to provide | Why it matters |
|---------|----------------|----------------|
| **Front matter** | Title, subtitle, author, date, `layout:` for cover | Sets document metadata and generates a branded cover slide |
| **Section structure** | Use `<!-- layout: DIVIDER 01 -->` between major sections | Creates visual breaks; without it, `## Heading` renders as a plain content slide |
| **Data tables** | Pipe-delimited tables with <= 7 columns | Keeps tables readable on 16:9 slides; more columns get cramped |
| **Flow diagrams** | `:::flow` with step labels and `{#hex}` colors | Vertical flow charts with optional inline layout (`A -> B -> C`) |
| **Card layouts** | `:::cards` with icon, title, color, and 2-4 bullet items per card | Best for 3-4 parallel concepts (e.g., priority buckets, checklists) |
| **Speaker notes** | `<!-- notes: ... -->` per slide | Presenter notes are embedded in the PPTX; invisible during presentation |
| **Color overrides** | `{#RRGGBB}` on flow/card items | Match your team's color theme; use one accent color for emphasis |
| **End slide** | `<!-- layout: END SLIDE 01 -->` with `# Thank You` or similar | A closing slide signals the deck is complete |

### Slide type guidance

| Content type | Best slide type | Example |
|--------------|----------------|---------|
| Process steps or pipelines | `:::flow` | Architecture diagrams, workflow routing |
| Parallel concepts (3-4 items) | `:::cards` | Trigger components, priority buckets, field definitions |
| Structured data with numbers | Pipe table | Scoring matrices, client comparisons, product catalogs |
| Narrative explanation | Content slide (bullets) | Formulas, business logic, worked examples |
| Key message or quote | `LARGE STATEMENT` layout | Executive summary, single takeaway |
| Visual break between sections | `DIVIDER 01` layout | Section headers |

### Dos and don'ts

- **Do** keep table columns to 7 or fewer — wider tables overflow on 16:9 slides
- **Do** use a consistent color theme — pick 1-2 hex colors and reuse them across flows and cards
- **Do** use `:::cards` for definition lists and checklists — the visual cards are easier to scan than bullet walls
- **Do** add speaker notes — they help presenters and document intent
- **Do** set `author:` in front matter — it overrides the template default in document properties
- **Don't** use icons in `:::flow` when you have 9+ rows — icon circles overflow the small boxes
- **Don't** rely on `## Heading` for section dividers — it renders as a plain content slide; use `<!-- layout: DIVIDER 01 -->` instead
- **Don't** put more than 4 cards in a `:::cards` block — they get too narrow to read

## Project structure

```
SlideGod/
├── input/               # Place .md source files here
├── output/              # Generated .pptx / .pdf land here
├── slide_god/
│   ├── __main__.py      # python -m slide_god entry point
│   ├── cli.py           # Interactive CLI
│   ├── parser.py        # Markdown -> data models
│   ├── models.py        # Dataclass definitions
│   ├── builder.py       # Data models -> PPTX
│   ├── brand.py         # Colors, fonts, dimensions
│   ├── icons.py         # SVG icon registry + PNG conversion
│   ├── pdf_converter.py # PPTX -> PDF (COM / LibreOffice)
│   └── assets/          # Template, logos, icons
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10+
- `python-pptx`, `PyYAML`, `svglib`, `PyMuPDF`, `reportlab`
- `comtypes` (Windows-only, for PowerPoint COM PDF export)
- For PDF without PowerPoint: LibreOffice installed and on PATH
