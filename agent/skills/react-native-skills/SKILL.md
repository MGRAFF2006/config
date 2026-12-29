---
name: vercel-react-native-skills
description: "Use for React Native or Expo performance work, platform-specific behavior, native integrations, gestures, animation, rendering issues and substantial architecture choices. Skip routine UI edits and web-only work."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# React Native Skills

Use this local Vercel reference selectively. Find the relevant topic below
and read its `rules/<rule-name>.md` file. The full compilation in `AGENTS.md`
is available for broader reviews.

Check the project's platform, installed versions and conventions first.
Use the examples to evaluate options. Let the actual problem and evidence
guide the choice. Keep working components and dependencies when they meet
the need. Adding a package needs a concrete benefit.

Verify the affected interaction on the target platform where possible. For
performance claims, compare the same workload, build and device before and
after. State which targets or measurements remain unverified.

## Quick Reference

### 1. List and scroll performance

- `list-performance-virtualize` - Consider virtualization for large or expensive lists
- `list-performance-item-memo` - Memoize list item components
- `list-performance-callbacks` - Stabilize callback references
- `list-performance-inline-objects` - Avoid inline style objects
- `list-performance-function-references` - Extract functions outside render
- `list-performance-images` - Optimize images in lists
- `list-performance-item-expensive` - Move expensive work outside items
- `list-performance-item-types` - Use item types for heterogeneous lists
- `scroll-position-no-state` - Keep nonvisual scroll offsets out of render state

### 2. Animation

- `animation-gpu-properties` - Animate only transform and opacity
- `animation-derived-value` - Use useDerivedValue for computed animations
- `animation-gesture-detector-press` - Consider Gesture.Tap for animated press feedback

### 3. Navigation

- `navigation-native-navigators` - Use native stack and native tabs over JS navigators

### 4. UI Patterns

- `ui-expo-image` - Evaluate expo-image for image loading and caching
- `ui-image-gallery` - Evaluate Galeria for image lightboxes
- `ui-pressable` - Use Pressable over TouchableOpacity
- `ui-safe-area-scroll` - Handle safe areas in ScrollViews
- `ui-scrollview-content-inset` - Use contentInset for headers
- `ui-menus` - Use native context menus
- `ui-native-modals` - Use native modals when possible
- `ui-measure-views` - Use onLayout, not measure()
- `ui-styling` - Match project styling conventions
- `design-system-compound-components` - Compose controls with explicit text and icon children

### 5. State Management

- `state-ground-truth` - Derive visual values from the underlying state
- `react-state-minimize` - Minimize state subscriptions
- `react-state-dispatcher` - Use dispatcher pattern for callbacks
- `react-state-fallback` - Show fallback on first render
- `react-compiler-destructure-functions` - Destructure for React Compiler
- `react-compiler-reanimated-shared-values` - Handle shared values with compiler

### 6. Rendering

- `rendering-text-in-text-component` - Wrap text in Text components
- `rendering-no-falsy-and` - Avoid falsy && for conditional rendering

### 7. Monorepo

- `monorepo-native-deps-in-app` - Keep native dependencies in app package
- `monorepo-single-dependency-versions` - Use single versions across packages

### 8. Configuration

- `fonts-config-plugin` - Use config plugins for custom fonts
- `imports-design-system-folder` - Organize design system imports
- `js-hoist-intl` - Hoist Intl object creation
