# BMN / Cyberpunk field workbench

## Direction

An instrument panel for practical security work: ink-blue surfaces, cyan actions and navigation, magenta patch targets, and squared typography. The theme uses clear rules and meaningful states instead of a decorative terminal, fake activity logs, or generic marketing panels.

Common criticisms of generic AI-built pages include interchangeable gradients, identical card grids, vague copy, and effects without a task-related purpose. These are design critiques, not a reliable detector of who authored a site. The practical response here is to make specific decisions about information hierarchy, content, navigation, and typography.

## Choices

- The chapter rail is flush with the viewport, not inside a centered page container. It has its own scroll region, so short screens can still reach every chapter.
- Desktop has three distinct regions: navigation, workspace, and instructions. Workspace and guide scroll independently. Smaller screens use a Workbench / Field Guide switch.
- Cyan identifies the current chapter and primary actions. Magenta marks code that needs attention and the deceptive promotion scenario. Color is accompanied by text, position, or an underline.
- Chapter indexes use actual saved positions. There are no invented scores, security grades, latency readings, or completion statistics.
- Small workspaces keep only the controls needed for the exercise. The larger explanations stay in the guide or an expandable disclosure.
- Password visibility, code copying, keyboard focus, menu dismissal, and last-step navigation support real actions. Copying source does not apply a repair, and advancing a step does not verify it.
- The Parcel shop and Trail Perks offer use related visual language but remain distinct fictional sites. Their request behavior and isolation boundaries are unchanged.

## Typography and assets

Chakra Petch provides squared headings; IBM Plex Sans handles longer text. Code uses the system's monospace font. Fonts are bundled locally, so the running app makes no third-party font requests.

Original fonts from the Google Fonts repository are distributed unchanged under the SIL Open Font License. Full licenses are included:

- [Chakra Petch license](../app/static/fonts/ChakraPetch-OFL.txt)
- [IBM Plex Sans license](../app/static/fonts/IBMPlexSans-OFL.txt)

## Accessibility and verification

The palette's tested normal-text combinations exceed 4.5:1, and the tested input/button borders exceed 3:1. There are visible focus states, skip links, labeled controls, reduced-motion rules, and responsive navigation. These checks are not a claim of complete WCAG conformance.

Browser automation was unavailable during this pass. Application tests, CSS parsing, font/resource checks, and calculated color contrast were used; real browser review at the intended viewport sizes remains necessary.

## Research

- [Oversight: making AI-generated sites less generic](https://supply.madebyoversight.com/guides/ai-generated-websites-less-generic): an example of the recurring critiques, used as design opinion rather than empirical evidence.
- [Nielsen Norman Group: usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/): emphasize relevant content, recognizable controls, feedback, and consistency.
- [W3C: minimum text contrast](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum): the basis for the normal-text contrast checks.
- [Google Fonts: Chakra Petch](https://github.com/google/fonts/tree/main/ofl/chakrapetch) and [IBM Plex Sans](https://github.com/google/fonts/tree/main/ofl/ibmplexsans): font assets and their licenses.
