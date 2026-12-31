# UVA Math Website Content Management Guidelines

This document provides comprehensive guidelines for maintaining content on the UVA Mathematics Department website.

## Common Tasks

Many content management requests come via email from department colleagues. These typically include:
- Posting seminar/colloquium abstracts
- Announcing conferences and workshops
- Updating speaker information
- Publishing award and defense announcements
- Adding job postings

When processing email requests, extract the key information (speaker names, titles, abstracts, dates, locations) and format according to the guidelines below.

---

## Seasonal maintenance

Several pages carry dates that expire on a yearly or per-term cycle — the seminar
archives, the competitions page, the contacts pages, the job-postings filter, and the
EGMT instructors on the class schedule. They are listed in
[`SEASONAL.md`](SEASONAL.md) with their due dates and the primary sources to re-check.

Read that file at the start of any session in this repository, whatever the month, and
tell Leo which items are due. Do not run a rollover unless asked.

The seminar rollover was done in August 2026, for 2026-27.

---

## Term class-schedule sheet

`schedule.tex` is the source of record for the public MATH class schedule. The generated
`schedule.html` supplies the reflowable snapshot at `/schedule/`; `schedule.pdf` is its
compact, tagged landscape print version. `f26.pdf` / `f26.tex` are the archival per-term
copies. The TeX source remains self-contained for a local LaTeX preview, but publishable
PDFs must be made with `python3 scripts/schedule/schedule_build.py`. It renders semantic
HTML with scoped table headers and exports through `scripts/accessibility/export_pdf.cjs`.
The source, screen HTML, and PDF include the supplementary notes and graduate weekly grid.

Install the pinned Node and Python dependencies using
[`scripts/accessibility/README.md`](scripts/accessibility/README.md). The exporter chooses
`PDF_PYTHON` when set, then `scripts/accessibility/.venv/bin/python`, then `python3`.
The build validates PDF/UA tags, checks the rendered text for rooms, and rejects PDFs
longer than four landscape Letter pages before staging either public PDF. The current
complete snapshot uses three pages with 8pt section rows. Review the rendered pages after
substantial schedule changes; do not reduce text size merely to meet an old page count.

`python3 scripts/schedule/update.py` (or `make schedule`) refreshes the meeting, enrollment,
and instructor cells from HoosList, regenerates HTML and the tagged PDF, restages the archival copies, and
rewrites the link blocks; a bare run reports and touches nothing, `--write` applies.
`scripts/schedule/post-commit` runs that same update once a day, on the first commit of the
day, and commits the result separately. The `uva-class-schedule` skill documents the whole
workflow, including installing both hooks.

Since August 2026 HoosList sits behind a Cloudflare managed challenge: it answers every
plain HTTP client with 403 whatever headers it sends, and the SIS class-search API that
would be the fallback now requires authentication. The challenge is passed by running its
JavaScript, so the page has to come from a real browser — and not a fresh automated one,
which Cloudflare fingerprints and blocks outright, harder than curl.

So the fetch falls back automatically to reading the page out of Chrome, via
`scripts/schedule/chrome_page.applescript`. `make schedule` and the daily hook work
unchanged: the fetch starts Chrome if it is closed, with no startup window so it stays
behind the other apps, and waits until it answers (Chrome is Claude's browser since
December 2026, not one left open all day). Opening the tab brings Chrome forward for a
fraction of a second; the fetch hands the keyboard back to the app that had it. They
need Chrome's **View > Developer > Allow JavaScript from Apple Events** turned on
(one-time per Chrome profile, Chrome remembers). The AppleScript
reuses a tab already showing the page, or opens one and closes it again. `--chrome` skips
the HTTP attempt that will be refused; it takes about a second.

Do not try to defeat the challenge itself, and do not add a save-the-page-by-hand path —
driving the browser Leo already uses is the supported route. The durable fix is an API or
allowlist from whoever runs HoosList.

Rooms are absent by design and must not be added: they are not public data. The build
refuses to run if any room argument is filled in, and `scripts/schedule/pre-commit` is a
hook that runs the same check against staged content (install it with
`ln -sf ../../scripts/schedule/pre-commit .git/hooks/pre-commit`; hooks are not cloned).

Five pages link the sheet inside a pair of `term-schedule-pdf` HTML comment markers, and all
five bodies are rewritten together by the build — so the marker pair must never appear as an
HTML comment in a file that is not one of those pages. Never hand-edit between the
markers; headings and surrounding prose go outside them. The block links the compact
PDF and the local HTML version of the same dated snapshot. Preserve that HTML link and
the separate HoosList/SIS links for current enrollment; the external services are not a
replacement for an accessible version of the stored snapshot. Avoid a fixed page count
in the generated block, since the schedule length changes each term.

---

## Course titles (`_data/courses.yml`)

`_data/courses.yml` is generated; never hand-edit it. Its one consumer is the `course`
include, which prints "MATH 3351 (Elementary Linear Algebra)" wherever a page cites a
course. It therefore carries titles, units and the graduate flag only. Descriptions and
prerequisites are the registrar's text: the site links to the catalog and does not mirror
them, because a mirrored prerequisite goes stale silently (the old copy was three to five
years behind SIS by September 2026).

`python3 scripts/courses/update.py` (or `make courses`) rebuilds the file from the public
SIS catalog endpoints; a bare run reports and touches nothing, `--write` applies. Run it
once a term, or when a course is renamed. A course that a page cites but SIS no longer
lists is kept with `sis_missing: true` and reported, so the page's sentence does not
break; whether the page should still name that course is a content decision.

The SIS endpoints need no login, but PeopleSoft answers a first request with a 302 that
sets a session cookie, so the client must keep a cookie jar and follow the redirect.

---

## Content Structure

The website uses [Jekyll](https://jekyllrb.com/) to generate static content from markdown files. All website edits are managed through [GitHub](https://github.com/uva-math/uva-math-code), with changes taking approximately 5 minutes to appear on the live site.

---

## UVA arXiv Tracker

Phase 1 tracker code lives under `scripts/uva_arxiv/`. Keep fetched sources, SQLite caches, and generated scratch data out of git; `scripts/uva_arxiv/cache/` is ignored except for `.gitkeep`. Manual curation files live under `scripts/uva_arxiv/data/`.

Role classification is front-matter-first in `roles.py`; directory names are only fallbacks or conflict checks. Current roster parsing in `roster.py` is keyed by `UVA_id`, not display name. Appointment history in `roster_history.py` uses git history plus current roster context, then applies manual appointment overrides. A display-name-only override must not replace inferred appointment intervals.

Evidence scripts produce review inputs, not accept/reject decisions. Missing Semantic Scholar/CrossRef metadata is incomplete metadata, and missing or absent UVA affiliation evidence is not a rejection reason.

Useful validation/debug commands:

```bash
python3 -m unittest discover -s scripts/uva_arxiv/tests
make uva-arxiv-check ARXIV_DB=/tmp/arxiv.sqlite ARXIV_SOURCES_DIR=/tmp/sources
make uva-arxiv-db-since-dry ARXIV_DB=/tmp/arxiv.sqlite ARGS="--limit 1"
python3 scripts/uva_arxiv/roster_history.py --dry-run --no-write --as-of YYYY-MM-DD
python3 scripts/uva_arxiv/s2_client.py smoke --id 2501.01234 --refresh
python3 scripts/uva_arxiv/crossref_client.py smoke --doi 10.xxxx/example --no-cache
```

---

## Post Creation and Management

### File Location

- All post files must be placed in the `_posts/` directory or one of its subdirectories
- Subdirectories (e.g., `_posts/conferences/`, `_posts/events/`, `_posts/IMS/`) are for organization only and don't affect the URL structure

### File Naming Convention

**CRITICAL**: Post filenames MUST follow this exact pattern:
```
YYYY-MM-DD-name-of-the-post.md
```

Where `YYYY-MM-DD` is **the date the file is created** (not the event date):

#### Examples:

**Correct:**
- `2023-11-15-announcing-upcoming-holiday-party.md` (created on Nov 15, 2023)
- `2025-03-12-james-teaching.md` (created on March 12, 2025, even if it announces a future event)
- `2025-04-08-AWM-mathclub-colloq.md` (created on April 8, 2025, even if the colloquium is on a different date)

**Incorrect:**
- `2023-12-20-announcing-upcoming-holiday-party.md` (using the future event date rather than creation date)
- `2025-05-17-final-exercises.md` (if created before May 17, this should use the creation date instead)

### Front Matter

Every post begins with YAML front matter, delimited by triple dashes (`---`):

```yaml
---
layout: post
title: "Title of Your Announcement"
event-date: 2025-05-09 12:00:00
multi-day-event: true
comments: false
categories: news events conferences swiper-news
published: true
image: __SITE_URL__/img/news_events/example-image.jpg
image-alt: "Description of the image for accessibility"
---
```

#### Required Front Matter Fields

- `layout: post` - Always use this for announcements
- `title` - The title displayed on both post rolls and the post page
- `categories` - Determines where the post appears (see Categories section below)

#### Recommended Front Matter Fields

- `event-date` - The actual date of the event (format: YYYY-MM-DD HH:MM:SS)
- `multi-day-event` - Set to `true` for events spanning multiple days
- `published` - Set to `true` by default. Set to `false` to hide a post completely

#### Optional Front Matter Fields

- `image` - Path to the post image (use `__SITE_URL__` prefix: `__SITE_URL__/img/news_events/image.jpg`). The image is not a link. It is scaled to at most 400px tall on the post page (800px with `image-tall: true`, used for posters) and in the featured box, 175px in the carousel, and 240px in the news grid and category pages.
- `image-alt` - Alternative text describing the image. **Required for the image to appear**: a post with `image` but no `image-alt` shows no image on the post page or in any news list.
- `image-address` - Path to the poster PDF, for poster posts. Posters are shown as the post image; the image is suppressed only for `virginia-math-bulletin` posts.
- `hide-this-item: true` - Hides post from main page but not from category pages or all news
- `permalink` - Custom URL for the post (default is `/YYYY/MM/name-of-the-post`)

`image-wide`, `more-text` and `good-md` still appear in older posts but have no effect in the news templates; only the AWM blog roll (`awm/blog.html`) still reads `image-address`, `image-wide` and `more-text`.

### Categories

Categories determine where posts appear on the website. Always include appropriate categories:

```yaml
categories: news events conferences
```

#### Key Categories:

- `news` - Required for posts to appear on the main page (up to 5 most recent)
- `events` - Use for all event announcements
- `conferences` - **Required** for all workshop, symposium, and conference announcements
- `major-news` - Makes the post appear larger at the top of the main page (for non-swiper posts)
- `swiper-news` - Includes post in the carousel/slider on the main page (limited to 6 posts)
- `virginia-mathematics-lectures` - For IMS lecture announcements
- `awards` - For award announcements
- `jobs` - For job opportunity posts
- `virginia-math-bulletin` - For Virginia Math Bulletin issues
- `ims` - For IMS-related announcements
- `ims-special` - For special IMS events

#### Category Usage Examples:

- Conference announcement: `categories: news events conferences`
- Featured award announcement: `categories: news awards swiper-news`
- Major department event: `categories: news events major-news`
- IMS lecture: `categories: news events virginia-mathematics-lectures ims`

### Content Display Controls

- **Carousel/Swiper**: Add `swiper-news` category to include a post in the main page carousel (limited to 6 posts)
- **Featured Box**: Posts with `major-news` that don't have `swiper-news` appear in a larger gray box below the carousel
- **Standard Display**: Other posts with the `news` category appear in the main news grid

### Post Content

- Use markdown for post content
- Place `<!--more-->` to separate the excerpt (shown in list views) from full content
- Include key details in the excerpt for visibility in post rolls
- Math formulas are supported using LaTeX syntax

### Images

- Store images in `/img/news_events/` or an appropriate subfolder of `/img/`
- Reference images with the `__SITE_URL__` prefix: `__SITE_URL__/img/news_events/image.jpg`
- For carousel/swiper posts, use an image with aspect ratio around 16:9 for best results
- For the main post image, use the `image` front matter field
- Additional images can be added manually in the post content using markdown

#### Combining Multiple Images

To combine multiple photos into a single wider image for carousel posts, use ImageMagick:
```bash
magick image1.png image2.png +append combined-output.png
```
This creates a horizontally combined image. The templates scale images by maximum height and width, so a wide image needs no extra front matter.

---

## Internal Links

Always use `{% raw %}{{site.url}}{% endraw %}` prefix for internal links instead of absolute or relative paths:

```
{% raw %}[Link text]({{site.url}}/path/to/page){% endraw %}
```

This ensures links work correctly across different environments.

---

## People References

### Finding People Files

People profile files are named by UVA computing ID (e.g., `ntr2qp.md`), not by person's name. To find someone's profile:
1. Search (grep) for their first or last name within `_departmentpeople/` to locate the file
2. Common fields to update: `personal_page`, `office`, `phone`, `image`

### Referencing People in Posts

To reference department members, use the person_info include rather than hardcoding names:

```
{% raw %}{% include person_info_just_name.html UVA_id="cc2wn" %}{% endraw %}
```

Available include formats:
- `person_info.html` - Full name, title, email, phone
- `person_info_just_name.html` - Just the person's name
- `person_info_email_only.html` - Name with email
- `person_info_no_phone.html` - Name, title, email (no phone)

---

## Publishing Workflow

1. Create a new file with the correct naming convention in the appropriate subfolder
2. Add all required front matter with appropriate categories
3. Write your content, separating excerpt with `<!--more-->`
4. Commit and push changes to GitHub (push immediately after committing, do NOT include AI attribution in commit messages)
5. Wait approximately 5 minutes for changes to appear on the live site

---

## Page Visibility

- **Main Page Carousel**: Shows up to 6 posts with `swiper-news` category
- **Main Page Featured Box**: Shows 1 post with `major-news` (without `swiper-news`)
- **Main Page News Grid**: Shows up to 6 regular posts with `news` category
- **All News Page**: Shows all published posts regardless of category
- **Category Pages**: Show all posts with specific categories (e.g., conferences page)

Use `hide-this-item: true` to hide items from the main page after they're no longer timely, while keeping them in archives.

---

## Special Post Types

### Defenses

PhD and DMP defense announcements should be created in `_posts/defenses/` with format:
```
YYYY-MM-DD-lastname-defense.md
```

Example categories: `categories: news events defenses`

### Job Postings

Job postings should be created in `_posts/jobs/` with format:
```
YYYY-MM-DD-jobs-YYYY.md
```

Example categories: `categories: news jobs`

---

For more detailed documentation, see the [website documentation pages](https://math.virginia.edu/doc/).

---

## Repository Structure Overview

This repository contains the source code for the University of Virginia Mathematics Department website (math.virginia.edu). It's a Jekyll-based static site that serves comprehensive information about the department's academic programs, people, research, and events.

### Key Technology Stack
- **Jekyll** - Static site generator that converts markdown to HTML
- **GitHub Actions** - Builds the site and syncs it to S3 (`.github/workflows/github-actions-s3-publish.yml`)
- **Markdown** - Primary content format
- **YAML** - Configuration and structured data

### Major Content Areas

1. **News & Events** (`_posts/`)
   - Organized by type: conferences, awards, defenses, jobs, events
   - Date-based naming: `YYYY-MM-DD-title.md`
   - Categories control where posts appear on the site

2. **People Profiles** (`_departmentpeople/`)
   - Separate folders for faculty, students, postdocs, staff
   - Files named by UVA computing ID (e.g., `ko5wk.md`)
   - Standardized profile format with front matter

3. **Academic Programs**
   - `undergraduate/` - Degree requirements, courses, advising
   - `graduate/` - PhD program, exams, funding
   - `seminars/` - Weekly seminar schedules

4. **Special Programs**
   - `IMS/` - Institute of Mathematical Sciences
   - `RTG_geomtop/` - NSF-funded Research Training Group
   - `awm/` - Women in Mathematics chapter
   - `drp/` - Directed Reading Program
   - `mathcircle/` - K-12 outreach

5. **Data Files** (`_data/`)
   - `courses.yml` - Course titles, generated from SIS (see "Course titles" above)
   - `seminars.yml` - Seminar configurations
   - `research_areas.yml` - Research group definitions

### Content Management Patterns
- Posts must include front matter with title, categories, and layout
- Internal links use `{% raw %}{{site.url}}{% endraw %}` prefix
- People references use include files rather than hardcoded names
- Categories determine post visibility on different pages
- Changes take ~5 minutes to appear on live site after GitHub commit

---

## Dark Mode Implementation

The website features a comprehensive dark mode that automatically adapts to user preferences and can be manually toggled.

### Key Features

1. **Automatic OS Detection**: The site respects the user's operating system dark mode preference on first visit
2. **Manual Toggle**: Users can override the OS preference using a toggle button in the navbar
3. **Persistent Preference**: User's choice is saved in localStorage and persists across sessions
4. **Smooth Transitions**: All color changes animate smoothly when switching themes

### Toggle Button Design

- **Location**: Main navbar, positioned to the left of "Support us" link
- **Mobile**: Remains visible on small screens, positioned to the left of the vertical dots menu on special pages
- **Design**: Dual-icon toggle showing both cloud-sun (day) and moon (night) icons with a sliding indicator
- **Interaction**: Click anywhere on the button to toggle between light and dark modes

### Technical Implementation

#### CSS Architecture

The dark mode uses CSS custom properties (variables) defined in `/css/main.css`:

```css
:root {
  --bg-color: #ffffff;
  --text-color: #212529;
  --card-bg: #ffffff;
  /* ... other light mode variables */
}

[data-theme="dark"] {
  --bg-color: #0a1628;  /* Very dark navy blue */
  --text-color: #e8e8e8;
  --card-bg: #1a2a3f;  /* Dark navy blue */
  /* ... other dark mode variables */
}
```

#### Color Scheme

The dark mode uses a sophisticated navy blue color palette aligned with UVA branding:
- **Background**: `#0a1628` (very dark navy)
- **Cards/Panels**: `#1a2a3f` (dark navy)
- **Hover States**: `#243448` (slightly lighter navy)
- **Active States**: `#003d7a` (UVA blue variation)
- **Text**: `#e8e8e8` (light gray)
- **Links**: `#4da3ff` (lighter blue for contrast)

#### JavaScript Functionality

Located in `_includes/footer.html`, the dark mode script:
1. Checks localStorage for saved preference
2. Falls back to OS preference if no saved preference
3. Applies theme by setting `data-theme` attribute on `<html>`
4. Handles toggle button clicks
5. Listens for OS theme changes (respects if user hasn't manually set preference)

### Component-Specific Styling

#### Navigation
- **Navbar**: Background remains light with adjusted toggle button colors
- **Hamburger/Dots**: Icons turn light gray (#e8e8e8) in dark mode
- **Dropdowns**: Dark backgrounds with appropriate contrast

#### Sidebars
- **List Groups**: Dark gray (#243448) backgrounds instead of white
- **Orange Headers**: Adjusted orange tones for visibility
- **Active Items**: UVA blue variation (#003d7a) for selected items

#### Content Areas
- **Cards**: All use dark navy backgrounds
- **Jumbotrons**: Special handling for major-news sections
- **Zebra Striping**: Alternating rows use darker navy (#162133)
- **Code Blocks**: Dark backgrounds with syntax highlighting

#### Forms
- **Search Bar**: Semi-transparent backgrounds with light borders
- **Input Fields**: Dark backgrounds with light text
- **Buttons**: Appropriate contrast adjustments

### Best Practices for Content Creators

1. **Images**: Ensure images have sufficient contrast for both light and dark modes
2. **Colors**: Avoid hardcoding colors in inline styles; use CSS classes instead
3. **Backgrounds**: Test content visibility in both modes before publishing
4. **Icons**: Use Font Awesome icons which automatically adapt to the theme

### Testing Dark Mode

To test dark mode functionality:
1. Click the toggle button in the navbar
2. Check that all text remains readable
3. Verify interactive elements maintain proper contrast
4. Ensure images and media display correctly
5. Test on both desktop and mobile devices

---

## Accessibility (WCAG 2.1 AA)

The website follows WCAG 2.1 AA accessibility standards. All new content and components must maintain these patterns.

### Skip Navigation

Every layout includes a skip-to-content link as the first child of `<body>`:
```html
<a href="#main-content" class="skip-link">Skip to main content</a>
```
The primary content area is wrapped in `<main id="main-content">`. The `.skip-link` class in `css/main.css` makes the link visually hidden until focused.

### Visually Hidden Text

Use Bootstrap 5's `visually-hidden` class (not the older `sr-only`) to hide text that should only be read by screen readers:
```html
<span class="visually-hidden">Description for screen readers</span>
```
A fallback definition exists in `css/main.css` in case Bootstrap's class is unavailable.

### ARIA Labels

- All icon-only links (social media, etc.) must have `aria-label` describing the link purpose
- Navigation landmarks (`<nav>`) must have unique `aria-label` values to distinguish them (e.g., "Main navigation", "Social media", "Undergraduate program")
- The search form uses `role="search"` and `aria-label="Site search"`
- The dark mode toggle uses `aria-pressed` to convey its state

### Focus Indicators

Never suppress focus outlines on interactive elements for keyboard users. The site uses visible focus indicators that meet 3:1 contrast ratio in both light and dark modes. Do not add `outline: none`, `box-shadow: none`, or the `shadow-none` class to buttons, links, or form controls unconditionally. If mouse-click focus rings need to be suppressed for aesthetic reasons, use the `:focus:not(:focus-visible)` pattern to preserve keyboard focus indicators.

### Carousel Accessibility

The main page Swiper carousel includes:
- A pause/play toggle button with dynamic `aria-label`
- Previous/next navigation buttons
- Keyboard navigation support
- Automatic pause when `prefers-reduced-motion: reduce` is active

### Reduced Motion

The site respects `prefers-reduced-motion: reduce` via a media query in `css/main.css` that disables transitions and animations. The carousel autoplay is also disabled for users who prefer reduced motion.
