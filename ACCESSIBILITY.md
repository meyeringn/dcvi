# Accessibility statement: What a general climate index misses

The Climate Burden Index lookup has its own statement: [burden/ACCESSIBILITY.md](burden/ACCESSIBILITY.md).

## Target

WCAG 2.2 Level AA. Disabled people are the primary audience.

## How it's tested

- **Automated, on every change:** before a change goes live, axe-core checks each page against WCAG 2.2 A and AA rules at phone (375px) and desktop (1280px) widths. Any failure is flagged on the pull request. [See the latest results](https://github.com/meyeringn/dcvi/actions/workflows/accessibility.yml).
- **Unit tests** (`node --test site/tests/*.test.js`) check that every English string has a Spanish one with the same placeholders, and that copy uses identity-first language.
- **By hand:** keyboard only, 375px and 1280px wide, and in Spanish.

Automated tools catch only some barriers. Disabled people still need to test.

## What's built in

- The chart is a picture of the data, not the only way to read it. Its text description gives the count, and every highlighted tract is in the table below it with all of its numbers.
- Highlighted tracts are larger dots drawn on top, and the legend names both groups, so the chart doesn't depend on colour alone.
- Every text colour pair is computed at 4.5:1 or better (listed at the top of `site/styles.css`). Chart marks are 3:1 or better against the page.
- A skip link, one `h1`, headings in order, visible focus, 44px controls, and a `lang` attribute that follows the language button.

## Known issues

| Issue | Workaround |
| --- | --- |
| The chart's hover details work with a mouse or touch, not the keyboard. | Every highlighted tract and its numbers are in the table below the chart. |
| On phones, the tract table scrolls sideways. | It's a labelled, keyboard-focusable scroll region. |
| Neighborhood names come from the data in English. | The rest of the page is in Spanish when Spanish is selected. |
| The Spanish text has not yet had a native-speaker review. | Report anything unclear (below). |

## Report a barrier

Open an issue with the **Access barrier** form in this repository, or email meyeringn@gmail.com with "DCVI comparison" in the subject.
