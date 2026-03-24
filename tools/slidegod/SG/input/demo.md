---
title: SlideGod
subtitle: Markdown to PowerPoint, Done Right
author: SlideGod Team
date: 2026-02-27
layout: TITLE PLAIN 01
---

<!-- layout: AGENDA -->
# Agenda

- Introduction to SlideGod
- The Build Pipeline
- Feature Showcase
- Supported Slide Types
- Setup Guide

---

# What is SlideGod?

SlideGod converts **Markdown** into polished, **Chubb-branded** PowerPoint decks in seconds.

- Write slides in a plain `.md` file with zero design effort
- Supports **bold**, *italic*, and ***bold-italic*** inline formatting
- Automatically applies Chubb brand colors, fonts, and logos
- Pick from **63 template layouts** to style any slide
- Export to **PPTX** or **PDF** with a single command

<!-- notes: Opening content slide demonstrating paragraphs, bullets, and inline formatting. -->

---

# The Build Pipeline

:::flow
file | Markdown
  - Author content in plain .md
  - YAML front matter for metadata
->
gears | Parser
  - Extracts slides and formatting
  - Detects layout directives
->
tools | Builder
  - Maps data to PPTX shapes
  - Applies Chubb brand styling
->
document | Output
  - Saves .pptx file
  - Optional PDF export
:::

<!-- notes: Each stage is a module in the slide_god package. The pipeline is fully automated. -->

---

# Feature Showcase

:::cards
shield | Brand Compliance {#F03C28}
- 63 Chubb template layouts
- Brand colors and fonts
- Automatic logo placement
---
gears | Flowchart Engine {#08ACC4}
- Inline A to B to C flows
- Visio-style detailed diagrams
- Decision diamonds and elbows
---
checklist | Card Layouts {#33C69C}
- Multi-column consulting cards
- Icon headers with color bars
- Chevron connectors between cards
---
data-analytics | Rich Content {#6526D9}
- Tables with branded styling
- Image slides with auto-scaling
- Speaker notes on any slide
:::

<!-- notes: These four pillars make SlideGod a complete presentation tool. -->

---

# Supported Slide Types

| Slide Type | Markdown Trigger | Description |
|------------|------------------|-------------|
| Content | # Title + bullets | Standard title and bullet points |
| Table | Pipe-delimited rows | Auto-styled header and zebra rows |
| Image | ![alt](path) | Centered and auto-scaled |
| Flowchart | :::flow ... ::: | Inline or Visio-style diagrams |
| Cards | :::cards ... ::: | Multi-column consulting layout |
| Template | layout directive | Any of 63 Chubb layouts |

<!-- notes: Slide type is auto-detected from the markdown content. Users can also force a template layout with a directive. -->

---

<!-- layout: DIVIDER 01 -->
## Setup Guide

Everything you need to get started with SlideGod.

---

# Installation

Set up your environment in three steps:

- **Step 1** - Clone the repository and create a virtual environment
  - Run `python -m venv .venv` then activate with `.venv\Scripts\activate`
- **Step 2** - Install dependencies from requirements
  - Run `pip install -r requirements.txt`
- **Step 3** - Verify the Chubb template is in `slide_god/assets/template/`
  - The branded `.pptx` template powers all 63 layouts

<!-- notes: Python 3.10+ required. Lato font should be installed on the system for body text rendering. -->

---

# Running SlideGod

The interactive CLI walks you through the entire workflow:

- **Launch** - Run `python -m slide_god` from the project root
- **Select** - Pick your `.md` file from the `input/` folder menu
- **Format** - Choose **PPTX only** or **PPTX + PDF** output
- **Output** - Generated files appear in the `output/` folder

PDF export uses PowerPoint COM automation on Windows. On macOS or Linux, LibreOffice headless is used as a fallback.

<!-- notes: The CLI is interactive and guides users through file selection and output format. -->

---

# Writing Your First Deck

:::flow
document-edit | Write Markdown -> file | Add Front Matter -> rocket | Run CLI -> document-pdf | Get PPTX
:::

<!-- notes: The four-step workflow from authoring to output. See README.md for full syntax reference. -->

---

# Markdown Tips

- Start with a **YAML front matter** block for title, subtitle, author, and cover layout
- Separate slides with `---` on its own line
- Use `# Heading` for slide titles, then add paragraphs and bullet points
- Apply any Chubb template layout with a layout directive comment
- Use `:::flow` for flowcharts, `:::cards` for card layouts, and pipe tables for data

<!-- notes: See README.md for complete markdown syntax reference and all available layout names. -->

---

<!-- layout: END SLIDE 01 -->
# Thank You

SlideGod - making presentations effortless.
