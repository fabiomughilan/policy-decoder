# Policy Decoder Design System (v2: bold modern, trustworthy)

## Product context
Policy Decoder turns an insurance policy (PDF) into a plain-language summary card. Every fact shows the exact quote and page it came from. Facts that can't be proven from the document are flagged UNVERIFIED; missing facts say "not stated". It can compare two policies field by field. Educational only, not insurance advice.
Audience: everyday policyholders, mostly non-technical, often anxious about hidden terms. Tone: confident, plain, trustworthy, never salesy.
Screens: Landing, Upload + results card, Compare two policies, Evaluation dashboard.

## Style direction: bold modern fintech
Confident and memorable, not generic SaaS. Large expressive type, strong color blocks that alternate light and deep navy sections, oversized numerals, layered product mockups (cards that overlap and float with soft shadows), a subtle blue-to-indigo gradient only in hero backgrounds and accent blocks, dotted-grid or fine-line background texture. Rich sections with real content, not empty space. No stock illustrations, no emoji, no glassmorphism.

## Color
- Background: #F6F8FB   Surface/card: #FFFFFF   Border: #E3E8EF
- Deep navy block: #0A1630   Ink: #0E1F3A   Muted text: #5B6B82   Muted on navy: #A9B7CF
- Primary: #1F5EFF   Primary hover: #1849CC   Primary tint: #EAF0FF
- Hero gradient: linear #1F5EFF to #4B3FE0 to #0A1630 (used only for hero and one accent block)
- Highlight accent (sparingly, on navy): #7CF0C8
- Verified: text #0F7A55, bg #E6F5EE   Unverified: text #A15C07, bg #FDF1DC   Different: #1F5EFF on #EAF0FF   Not stated: #5B6B82 on #EEF1F5   Error #C2362B

## Typography
Inter (400/500/600/700/800). Display headlines 64-80px, weight 800, tight tracking (-0.03em), line-height 1.05. H2 40/46 bold. H3 22/30 semibold. Body 17/28. Captions 12 uppercase, tracking 0.06em. Oversized stat numerals 72px bold. Tabular figures for numbers; quotes in a left-ruled block.

## Spacing & shape
4px grid; section padding 96-128px vertical. Max width 1200px. Radius: cards 20px, inputs/buttons 12px, badges 999px. Shadows: layered, e.g. 0 2px 4px rgba(10,22,48,0.06), 0 24px 60px rgba(10,22,48,0.14) on floating mockups.

## Components
Buttons 52px high, primary filled blue with soft shadow, secondary outlined; on navy, white-filled. Floating "result card" mockup with fact rows, status badges, expanded source quote. Status badges with icon + text. Comparison table with tinted differing rows. Stat tiles with large numerals and thin bars. Trust-point cards with line icons (Lucide style, 1.75px). Persistent slim disclaimer bar "Educational, not insurance advice".

## Motion
Subtle: 150ms hover, 200ms expand; hero cards may float with a gentle 6s drift. Respect prefers-reduced-motion.

## Accessibility
WCAG AA contrast (check white on gradient and #7CF0C8 on navy), visible focus ring, status never by color alone, 44px targets.

## Content rules
Plain language. Never recommend a policy or say "good"/"bad". Sample data: Example Health Shield Policy, Sum insured Rs. 5,00,000, 20% co-pay at 61+, 36-month pre-existing wait, 30-day initial wait.

---
## UPDATE: Warm Sunrise palette + Polished motion (supersedes the "no gradients" rule above, for accents only)

### Added colours (keep every colour above; status colours stay green/amber/blue so meaning never changes)
- Coral accent: #FF6B4A (hover #E8553A), Sun amber accent: #FFB020, Peach tint: #FFF1EA, Warm page background: #FFFAF5
- Sunrise gradient (accents only): linear-gradient(135deg, #1F5EFF 0%, #7A5CFF 35%, #FF6B4A 75%, #FFB020 100%)
- Soft sunrise wash (backgrounds): linear-gradient(180deg, #FFF1EA 0%, #EAF0FF 100%)
Use the gradient ONLY on: the hero background or headline highlight, primary call-to-action buttons, the top accent line of stat tiles, active nav underline, and progress bars. Body text, tables and status badges stay flat and high-contrast.
Cards remain white with the soft shadow; page background becomes the warm #FFFAF5.

### Motion (Polished)
- Page load: elements fade-up (opacity 0 to 1, translateY 12px to 0, 450ms ease-out), staggered 60ms per item (fact rows, tiles, table rows).
- Hero: slow animated gradient drift (12s infinite alternate) and two soft blurred colour blobs floating 8-10s.
- Numbers (stat tiles, summary counts) count up from 0 over 900ms.
- Hover: cards lift translateY(-3px) with a stronger shadow (180ms); buttons lift 1px and brighten; press scales to 0.98.
- Badges: Verified check icon pops (scale 0.6 to 1, 250ms) when revealed.
- Expand/collapse of "Source" quotes animates height and opacity (220ms).
- Dropzone: gentle pulsing coral ring on hover and when a file is dragged over.
- Loading state: shimmering skeleton rows and an animated sunrise progress bar.
- Scroll reveal on the landing page for each section.
- ALL motion is disabled or reduced to a simple fade under prefers-reduced-motion.
