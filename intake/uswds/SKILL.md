---
name: uswds
description: Use this skill when building or reviewing web UI for a project that uses the U.S. Web Design System (USWDS). It helps developers and designers use real USWDS components, design tokens and Sass settings instead of invented markup. Produces USWDS-conformant HTML/CSS/JS verified against the official docs.
author: Larry Brem
subject_matter_expert: Larry Brem
Language: HTML, CSS/Sass, JavaScript
Framework: USWDS 3.x (framework-agnostic; React/Angular/Vue/Django wrappers noted below)
---

# USWDS (U.S. Web Design System)

## Purpose
Keep AI-assisted and hand-written UI faithful to USWDS. USWDS is open source (public domain/CC0) and its components, tokens and guidance are available as code and docs. No Figma license is needed to use USWDS.

## When to Use
Use this skill when:
- Building, editing or reviewing pages/components in a project that depends on `@uswds/uswds` or uses `usa-*` classes.
- Choosing colors, spacing, typography or other tokens for a federal-style UI.
- Asking where to get USWDS markup, tokens or design assets.

Do not use this skill when:
- The project uses a different design system (e.g., Material, Bootstrap).
- The task is only about backend logic with no UI.

## Inputs
- The project's installed USWDS version (check `package.json` / `npm ls @uswds/uswds`).
- The component or page to build.
- Framework in use (plain HTML, React, Django, etc.).

## Output
Return:
1. Markup/CSS/JS using published USWDS class names and tokens
2. Which component page(s) the markup was checked against, and the USWDS version
3. Assumptions, version mismatches, and accessibility checks run or not run

## Source of truth (official, in priority order)
- Docs index for AI tools: https://designsystem.digital.gov/llms.txt
- Component pages (markup, usage, accessibility): https://designsystem.digital.gov/components/overview/
- Design tokens: https://designsystem.digital.gov/design-tokens/
- Code: https://github.com/uswds/uswds (`npm install @uswds/uswds`). Twig templates in the repo are not the preferred markup source; copy HTML from the component pages.
- Settings (Sass): https://designsystem.digital.gov/documentation/settings/
- Design kits (optional, designers only): https://github.com/uswds/uswds-for-designers and the "USWDS design kit (beta)" on Figma Community. A `.fig` file requires a Figma login to open; developers do not need it.
- Community wrappers (React, CMS, etc.) are not maintained by the USWDS team: https://designsystem.digital.gov/documentation/implementations/

## Workflow
1. **Check version.** Read the project's installed `@uswds/uswds` version. Compare with the release the docs describe (llms.txt states the current release; 3.14.0 when this skill was written). If the project is older, say so and verify features exist in that version via the repo release notes.
2. **Find the component page** for what you are building. Copy the documented markup and class names. Do not hand-write replacements for components that exist.
3. **Use tokens and utilities first** (spacing units, color tokens, `usa-` and utility classes) before raw CSS values.
4. **Customize through Sass settings**, not by overriding compiled CSS. Import only needed packages.
5. **Use the package's JavaScript** for interactive components (accordion, modal, date picker, etc.). In SPA frameworks, initialize it after render, or use a maintained wrapper.
6. **Verify every `usa-*` class** exists in the docs or in `node_modules/@uswds/uswds`. Do not invent class names.
7. **Run the accessibility tests** published at `/components/{component}/accessibility-tests/` against the finished implementation, and state which were run.
8. Return the result with version, sources, and open issues.

## Quality Checklist
- [ ] Markup matches the component page for the project's USWDS version
- [ ] Only real `usa-*` classes and documented tokens used
- [ ] Customization is via Sass settings, not CSS overrides
- [ ] Interactive components use USWDS JS or a maintained wrapper
- [ ] Accessibility tests run or explicitly listed as not run
- [ ] No fabricated facts about versions, licensing or features

## Guardrails
- No secrets or sensitive data in outputs.
- Don't invent policy/compliance requirements; USWDS supports Section 508/WCAG but a project must still verify its own implementation.
- Third-party packages (community MCP servers, wrappers) are not GSA products; follow your DOC's software approval process before adding them.
- Flag uncertainty clearly. If docs and installed version disagree, say so.
