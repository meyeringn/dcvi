# Accessibility Statement: Climate Burden Index

I'm a Disabled civic technologist, and I build Climate Burden Index with Disabled people as the primary user, not an afterthought. This page says what has been tested, what I know still needs work, and how to tell me about a barrier.

**Live site:** https://meyeringn.github.io/dcvi/burden/

## Target

Climate Burden Index aims to meet the **Web Content Accessibility Guidelines (WCAG) 2.1, Level AA**.

## How it's tested

- **Automated, on every change:** before a change goes live, axe-core checks each page against WCAG 2.2 A and AA rules at phone (375px) and desktop (1280px) widths. Any failure is flagged on the pull request. [See the latest results](https://github.com/meyeringn/dcvi/actions/workflows/accessibility.yml).
- **Automated:** not yet part of the weekly portfolio check.
- **Manual review:** not yet completed. Planned: keyboard-only use, NVDA and VoiceOver screen readers, and 200% zoom on a phone-width screen.

Automated tools catch only some barriers. Until the manual review is done, please treat this tool as tested by machine, not yet by people.

## Fixed in December 2026

- **Text contrast (WCAG 1.4.3):** the red buttons ("Look up" and the main button), the red highlights in the scrolling ticker, and the grey "0–19" label on the Lower tier were below the 4.5:1 minimum (as low as 2.5:1). Each now meets it. The buttons use a deeper red behind white text (5.3:1), the red highlight text is a little brighter (4.9:1), and the Lower tier label uses the page's muted grey (4.9:1). The tier bars and map colors did not change.

## Known issues

| Issue | Who it affects | Workaround | Status |
| --- | --- | --- | --- |
| There is no "skip to content" link. | Keyboard users | The ZIP lookup is the first form on the page; press Tab to reach it. | Planned |
| The scrolling ticker near the top moves on its own. | People who are distracted by motion | Use its pause button, or turn on your device's "reduce motion" setting, which stops it. | By design |

## Report a barrier

If something doesn't work for you, I want to know.

- [Open an issue](https://github.com/meyeringn/dcvi/issues/new?title=Accessibility%20barrier) (requires a free GitHub account), or
- Email meyeringn@gmail.com with "Accessibility" in the subject line.

Please describe what you were trying to do, what happened, and what device, browser, or assistive technology you use. I aim to reply within 5 business days.

**Last updated:** December 2026
