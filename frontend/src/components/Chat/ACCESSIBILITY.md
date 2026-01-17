# Chat Component Accessibility Documentation

This document describes the accessibility (a11y) features implemented in the Grid AutoPilot chat components, following WCAG 2.1 AA standards.

## Overview

All chat components have been enhanced with comprehensive accessibility support including:
- **ARIA labels and roles** for screen reader support
- **Keyboard navigation** for all interactive elements
- **Focus management** for optimal user experience
- **Live regions** for dynamic content announcements
- **Semantic HTML** for better structure

## Components

### 1. ChatInput (`parts/ChatInput.tsx`)

**ARIA Attributes:**
- `role="region"` on container with `aria-label` for context
- `aria-describedby` linking input to hint and disclaimer text
- `aria-invalid={false}` for form validation state
- `aria-disabled` on send button when disabled
- `aria-keyshortcuts="Enter"` documenting keyboard shortcuts

**Keyboard Navigation:**
- `Enter` - Send message
- `Shift+Enter` - New line in message
- `Escape` - Blur/unfocus input field

**Screen Reader Support:**
- Input automatically focused when chat opens
- Status hints use `role="note"` for important information
- Button includes keyboard shortcut in title attribute

**Features:**
- Auto-focus input when chat opens
- Disabled state properly communicated
- Visual focus indicators with ring styles

### 2. MessageBubble (`parts/MessageBubble.tsx`)

**ARIA Attributes:**
- `role="article"` for each message container
- `aria-labelledby` linking to message content
- `role="region"` on message content with author label
- `role="status"` with `aria-live="polite"` for copy announcements
- `aria-pressed` on copy button to indicate state

**Keyboard Navigation:**
- `Tab` - Focus message for keyboard users
- `Ctrl+C` / `Cmd+C` - Copy message content when focused
- Message copy button is keyboard accessible

**Screen Reader Support:**
- Each message announces author (user/assistant)
- Copy action announces success to screen reader
- Latest message auto-scrolls into view
- Decorative icons marked with `aria-hidden="true"`

**Features:**
- Focusable messages with visual indicators
- Status announcements for actions
- Screen-reader-only text with `.sr-only` class

### 3. ChatBody (`parts/ChatBody.tsx`)

**ARIA Attributes:**
- `role="log"` on message container (chat history)
- `aria-live="polite"` for new message announcements
- `aria-atomic="false"` - only announce changes
- `aria-relevant="additions text"` - what changes to announce
- `role="status"` on empty state and loading indicators

**Keyboard Navigation:**
- `Tab` - Navigate through messages
- Message list is scrollable and keyboard accessible

**Screen Reader Support:**
- Dynamic message count in container label
- New messages announced as they arrive
- Loading states clearly announced
- Empty state provides helpful context

**Features:**
- Auto-scroll to latest message
- Loading spinner with text alternative
- Streaming content updates announced

### 4. ChatHeader (`parts/ChatHeader.tsx`)

**ARIA Attributes:**
- `role="banner"` on header with `aria-labelledby`
- `role="toolbar"` on button group
- `aria-pressed` on toggle buttons (settings, expand)
- `aria-keyshortcuts` documenting keyboard shortcuts
- `role="status"` on context platform indicator

**Keyboard Navigation:**
- `Enter` / `Space` - Activate buttons
- `Escape` - Close chat window
- `Tab` - Navigate between buttons
- All buttons fully keyboard accessible

**Screen Reader Support:**
- Title in semantic `<h1>` tag
- Button purposes clearly labeled
- Keyboard shortcuts announced
- State changes (expanded/collapsed) communicated

**Features:**
- Consistent button states
- Visual focus indicators
- Keyboard shortcut hints in tooltips

### 5. ChatSettings (`parts/ChatSettings.tsx`)

**ARIA Attributes:**
- `role="region"` with `aria-label` on settings panel
- `role="group"` grouping related form controls
- `aria-labelledby` linking labels to controls
- `aria-valuemin/max/now/text` on range slider
- `aria-describedby` for additional control descriptions
- `<output>` element for live value display

**Keyboard Navigation:**
- `Tab` - Navigate through settings controls
- `Arrow keys` - Adjust slider values
- Standard form control keyboard behavior

**Screen Reader Support:**
- Slider value changes announced via `aria-live="polite"`
- Descriptive help text with `.sr-only` class
- Labels properly associated with controls
- Purpose of each setting clearly communicated

**Features:**
- Semantic form elements
- Live value feedback
- Screen-reader-only descriptions
- Focus management

### 6. ProviderDropdown (`parts/ProviderDropdown.tsx`)

**ARIA Attributes:**
- `role="listbox"` on dropdown menu
- `role="option"` on each selectable item
- `aria-expanded` on trigger button
- `aria-haspopup="listbox"` indicating dropdown type
- `aria-controls` linking button to dropdown
- `aria-selected` on selected options
- `role="group"` for model variant sections

**Keyboard Navigation:**
- `Enter` / `Space` - Open dropdown or select option
- `Escape` - Close dropdown and return focus
- `ArrowDown` / `ArrowUp` - Open dropdown (when closed)
- `Tab` - Navigate through options when open

**Screen Reader Support:**
- Selected option clearly indicated
- Options announce selection state
- Focus returns to trigger on close
- Check icon includes descriptive label

**Features:**
- Full keyboard dropdown control
- Visual focus indicators
- Escape to close pattern
- Focus management

### 7. CardBase (`cards/CardBase.tsx`)

**ARIA Attributes:**
- `<article>` semantic element for card
- `<header>` and `<footer>` semantic elements
- `aria-labelledby` linking to card title
- `role="button"` on expandable headers
- `aria-expanded` on expandable cards
- `aria-controls` linking header to content
- `role="region"` on card content
- `role="toolbar"` on action bar

**Keyboard Navigation:**
- `Enter` / `Space` - Toggle card expansion
- `Tab` - Navigate through action buttons
- Action buttons fully keyboard accessible

**Screen Reader Support:**
- Semantic HTML structure
- Expansion state announced
- Action purpose clearly labeled
- Card structure navigable

**Features:**
- Semantic landmark elements
- Keyboard expansion toggle
- Visual focus indicators
- Clear state communication

## Global Accessibility Features

### Focus Management
- All interactive elements have visible focus indicators
- Focus rings use theme colors (`focus:ring-2 focus:ring-grid-accent/50`)
- Focus returns to logical element after dialogs close
- Focus trapped in dropdowns until closed

### Screen Reader Classes
- `.sr-only` class for screen-reader-only content
- Decorative icons use `aria-hidden="true"`
- Important state changes announced via live regions

### Keyboard Shortcuts
| Shortcut | Action | Context |
|----------|--------|---------|
| `Enter` | Send message | Chat input |
| `Shift+Enter` | New line | Chat input |
| `Escape` | Close/blur | Chat input, dropdowns, chat window |
| `Ctrl/Cmd+C` | Copy message | Focused message |
| `Space` / `Enter` | Activate button | All buttons |
| `Tab` | Navigate forward | Global |
| `Shift+Tab` | Navigate backward | Global |

### Live Regions
- Message list: `aria-live="polite"` (new messages announced)
- Copy status: `aria-live="polite"` (copy success announced)
- Loading states: `role="status"` (AI thinking announced)
- Value changes: `aria-live="polite"` (slider changes announced)

### Semantic HTML
- `<header>`, `<footer>`, `<article>` for structure
- `<nav>` with `role="toolbar"` for button groups
- `<h1>` for chat title
- `<label>` and `<output>` for form controls
- Proper heading hierarchy

## Testing Recommendations

### Screen Reader Testing
- **NVDA** (Windows) - Test with Firefox
- **JAWS** (Windows) - Test with Chrome/Edge
- **VoiceOver** (macOS) - Test with Safari
- **TalkBack** (Android) - Test mobile responsive

### Keyboard Testing
1. Navigate entire chat using only keyboard
2. Verify all buttons are reachable via Tab
3. Test keyboard shortcuts work as documented
4. Ensure focus is always visible
5. Verify modal focus trapping

### Automated Testing Tools
- **axe DevTools** - Browser extension for automated checks
- **Lighthouse** - Accessibility audit in Chrome DevTools
- **WAVE** - Web accessibility evaluation tool
- **Pa11y** - Command-line accessibility testing

### Manual Checks
- [ ] All images have alt text (or aria-hidden if decorative)
- [ ] Color contrast meets WCAG AA (4.5:1 for text)
- [ ] All interactive elements keyboard accessible
- [ ] Focus indicators visible on all focusable elements
- [ ] Form inputs have associated labels
- [ ] Dynamic content changes announced
- [ ] Error messages accessible and clear
- [ ] Time-based content can be paused/controlled

## WCAG 2.1 AA Compliance

### Level A (Met)
✅ 1.1.1 Non-text Content - All icons marked decorative or have labels
✅ 1.3.1 Info and Relationships - Semantic HTML structure
✅ 2.1.1 Keyboard - All functionality available via keyboard
✅ 2.1.2 No Keyboard Trap - Users can navigate away from all elements
✅ 2.4.1 Bypass Blocks - Semantic landmarks for navigation
✅ 3.2.1 On Focus - No unexpected context changes
✅ 4.1.2 Name, Role, Value - All interactive elements properly labeled

### Level AA (Met)
✅ 1.4.3 Contrast (Minimum) - Text meets 4.5:1 contrast ratio
✅ 2.4.6 Headings and Labels - Descriptive headings and labels
✅ 2.4.7 Focus Visible - Clear focus indicators on all elements
✅ 3.2.4 Consistent Identification - UI patterns consistent throughout
✅ 4.1.3 Status Messages - Live regions announce dynamic changes

## Best Practices Implemented

1. **Progressive Enhancement** - Core functionality works without JavaScript
2. **Semantic HTML** - Use native elements where possible
3. **ARIA Sparingly** - Only add ARIA when HTML semantics insufficient
4. **Keyboard First** - Design interactions for keyboard users
5. **Focus Management** - Logical tab order and visible focus
6. **Live Regions** - Announce important dynamic updates
7. **Error Recovery** - Clear error messages with recovery actions
8. **Consistent Patterns** - Reusable interaction patterns
9. **Documentation** - Code comments explain a11y decisions
10. **Testing** - Regular testing with assistive technologies

## Resources

- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [ARIA Authoring Practices Guide](https://www.w3.org/WAI/ARIA/apg/)
- [WebAIM Resources](https://webaim.org/resources/)
- [MDN Accessibility](https://developer.mozilla.org/en-US/docs/Web/Accessibility)

## Future Improvements

- Add skip links for faster navigation
- Implement high contrast mode support
- Add reduced motion preferences support
- Provide text size adjustment controls
- Add language attribute management
- Implement comprehensive E2E accessibility tests
