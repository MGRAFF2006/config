---
name: frontend-design
description: "Use for new product interfaces, substantial UI redesigns, visual identities and creative websites. Handle routine UI fixes directly. Use the HTML skill for report visuals."
license: Complete terms in LICENSE.txt
---

# Frontend design

Adapted from Anthropic's frontend-design skill. Rewritten for Mathis's
design and collaboration preferences.

Start with the people using the product, their primary action and the
conditions in which they use it. Inspect the brief, references, current
interface and project requirements. Use representative content throughout.

## Decide what is open to change

- **Existing products.** Reuse the established visual language and components
  by default. Keep familiar interactions easy to find. Make routine fixes and
  additions directly.
- **Requested redesigns.** An explicit visual redesign, rebrand or request
  for a fresh look opens the current theme to change. You may replace the
  palette, typography, layout and components within the requested scope
  without asking for permission to depart from the old style. Respect what
  Mathis wants to keep and any binding requirements. A narrower request
  such as simplifying navigation leaves unrelated styling alone.
- **New products.** Build the visual direction around the product's actual
  work. Give frequent actions, important information and recovery from
  mistakes the prominence they deserve.
- **Creative websites.** Let the subject and supplied material guide an
  expressive composition. Explore typography, imagery, rhythm and motion
  where they help convey the idea. Keep the primary action clear.

## Involve Mathis when establishing a product identity

For a substantial new product with an open visual direction, build two or
three genuinely different working mockups before committing to one direction.
Use the same realistic content and let Mathis try the same key interaction
in each. Vary layout, hierarchy or interaction in ways that matter to the
user. Color swaps alone provide little to compare.

Present the mockups together with stable labels, explain the main tradeoff
and recommend one. Let Mathis choose, combine or refine them. Continue work
independent of that decision. Once the direction is clear, proceed within
the authorized scope. A mockup request alone ends with the mockups.

Use a direction Mathis has already chosen. Skip the comparison when he asks
for a single approach or leaves the choice to you. Keep ordinary changes
moving without a design approval round.

## Build and verify

Use clear action labels and the same terminology across the flow. Design
relevant loading, empty, error and success states. Make feedback visible
and give people a way to recover. Preserve keyboard access, visible focus,
contrast, usable touch targets and reduced motion.

Exercise the main flow at relevant screen sizes with realistic data and
long labels. Check for clipping, awkward wrapping and layout shifts. Inspect
the rendered result using an authorized test environment. Share useful
evidence and say what remains unverified. Follow the
[development workflow](../../workflows/development.md#code-and-proof).
