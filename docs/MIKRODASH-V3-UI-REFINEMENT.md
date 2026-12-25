# MikroDash-inspired UI refinement V3

Branch: `feature/olt-mikrodash-v3-ui`
Base: `feature/olt-mikrodash-v2`

## Scope
- Refine the OLT operator dashboard visual hierarchy and spacing.
- Restore a clear dark navigation rail and consistent top header.
- Increase readability of KPI gauges, overview cards, module cards, traffic panels, and chassis slots.
- Use a restrained navy / teal / green palette and responsive layouts.
- Keep existing OLT data bindings, HTML structure, JavaScript behavior, Flask APIs, authentication, and CLI commands unchanged.

## Verification required
- Run HTML/inline-JavaScript syntax checks.
- Browser-test desktop, tablet, and mobile layouts.
- Confirm sidebar visibility, collapse behavior, navigation, RTL, and dark mode.
- Confirm all live values and interactions still behave as before.
- Do not merge or deploy to the production service until visual review is approved.
