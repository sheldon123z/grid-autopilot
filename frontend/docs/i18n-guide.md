# Frontend i18n Quick Guide

## Quick Start

### Import the hook
```typescript
import { useTranslation } from '@/hooks/useTranslation';
```

### Use in components
```typescript
function MyComponent() {
  // With namespace (recommended)
  const { t, locale, isZh } = useTranslation('myNamespace');

  return (
    <div>
      <h1>{t('title')}</h1>
      <p>{t('description')}</p>
    </div>
  );
}
```

## Translation Namespaces

### GMCP Module
- `timeSeries` - Time Series Analyzer page
- `topology` - Topology Viewer page
- `knowledgeGraph` - Knowledge Graph Explorer page
- `consistency` - Consistency Checker page

### ISDP Module
- `scheduling` - Scheduling Panel page
- `retrieval` - Knowledge Retrieval page
- `riskAssessment` - Risk Assessment page
- `ticketManagement` - Ticket Management page

### FCDS Module
- `diagnosisPanel` - Diagnosis Panel page
- `situationAwareness` - Situation Awareness page
- `decisionCenter` - Decision Center page

### Common
- `common` - Shared UI strings (buttons, status, actions)
- `nav` - Navigation menu items
- `errors` - Error messages
- `confirm` - Confirmation dialogs

## Adding New Translations

### 1. Add to zh-CN.ts
```typescript
// frontend/src/locales/zh-CN.ts
export const zhCN = {
  myFeature: {
    title: '我的功能',
    description: '这是一个功能描述',
    action: '执行操作',
  },
};
```

### 2. Add to en-US.ts
```typescript
// frontend/src/locales/en-US.ts
export const enUS: Locale = {
  myFeature: {
    title: 'My Feature',
    description: 'This is a feature description',
    action: 'Execute Action',
  },
};
```

### 3. Use in component
```typescript
const { t } = useTranslation('myFeature');
<h1>{t('title')}</h1>
```

## Common Patterns

### Basic Translation
```typescript
const { t } = useTranslation('timeSeries');
<button>{t('export')}</button>
```

### With Common Strings
```typescript
const { t } = useTranslation('common');
<button>{t('actions.save')}</button>
<span>{t('status.loading')}</span>
```

### Check Current Locale
```typescript
const { locale, isZh } = useTranslation();
const greeting = isZh ? '你好' : 'Hello';
```

### Switch Locale
```typescript
const { setLocale, toggleLocale } = useTranslation();

// Set specific locale
<button onClick={() => setLocale('en-US')}>English</button>

// Toggle between zh-CN and en-US
<button onClick={toggleLocale}>切换语言 / Toggle</button>
```

### Variable Substitution
```typescript
// In locale file
export const zhCN = {
  myFeature: {
    itemCount: '共 {count} 项',
  },
};

// In component
const { t } = useTranslation('myFeature');
<span>{t('itemCount', { count: 5 })}</span>
// Output: "共 5 项"
```

## Bilingual Helper (for dynamic content)

Use `useBilingual` for content not in translation files:

```typescript
import { useBilingual } from '@/hooks/useTranslation';

function DynamicComponent({ enText, zhText }) {
  const { bi } = useBilingual();
  return <span>{bi(enText, zhText)}</span>;
}

// Usage
<DynamicComponent enText="Hello" zhText="你好" />
```

## Chart Labels Translation

For ECharts options:

```typescript
const { t } = useTranslation('timeSeries');

const chartOption: EChartsOption = {
  xAxis: {
    name: t('timeAxis'),
  },
  yAxis: {
    name: t('valueAxis'),
  },
  series: [{
    name: t('signalStrength'),
    data: [...],
  }],
  tooltip: {
    formatter: (params) => {
      return `${t('current')}: ${params.value}`;
    },
  },
};
```

## Empty States & Error Messages

```typescript
const { t } = useTranslation('timeSeries');

// Empty state
{data.length === 0 && (
  <div>{t('noSignalData')}</div>
)}

// Error handling
{error && (
  <div>{t('streamDisconnected')}</div>
)}

// Loading state
{loading && (
  <div>{t('common.loading')}</div>
)}
```

## Form Labels & Placeholders

```typescript
const { t } = useTranslation('myFeature');

<input
  type="text"
  placeholder={t('searchPlaceholder')}
  aria-label={t('searchLabel')}
/>

<label>{t('fieldLabel')}</label>
```

## Best Practices

### ✅ DO
- Always use namespaces for page-specific translations
- Keep translation keys semantic and descriptive
- Reuse `common` namespace for shared strings
- Add both zh-CN and en-US translations together
- Use `t()` for all user-facing strings

### ❌ DON'T
- Hardcode Chinese or English strings in components
- Create deeply nested translation keys (max 2-3 levels)
- Mix translation keys across namespaces
- Forget to add translations to both locale files

## File Structure

```
frontend/src/
├── locales/
│   ├── index.ts          # Locale system exports
│   ├── zh-CN.ts          # Chinese translations
│   └── en-US.ts          # English translations
├── hooks/
│   └── useTranslation.ts # Translation hook
└── stores/
    └── appStore.ts       # Global locale state
```

## Debugging

### Missing Translation
If a key is missing, the key path will be displayed:
```
"myFeature.missingKey" (instead of translated text)
```

### Type Checking
TypeScript will warn about incorrect key paths in most cases.

### Browser Console
Enable translation debugging:
```typescript
// In development mode
if (import.meta.env.DEV) {
  console.log('Current locale:', locale);
  console.log('Translation key:', 'myFeature.title');
  console.log('Translated text:', t('title'));
}
```

## Available Locales

- `zh-CN` - Chinese (Simplified) [Default]
- `en-US` - English (United States)

## Need Help?

- Check existing pages for translation patterns
- Review `frontend/src/locales/zh-CN.ts` for available keys
- Ask the team if unsure about key naming
