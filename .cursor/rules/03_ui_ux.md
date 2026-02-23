# UI/UX Guidelines for Dafter (دفتر) Platform

## Language and Layout
- **Arabic ONLY** - no multi-language support
- **RTL (Right-to-Left) layout** for all UI components
- All text labels, messages, and content in Arabic
- RTL support for forms, datatables, modals, navigation
- Use proper Arabic typography and text direction

## Styling Requirements
- Professional enterprise UI design
- Responsive design for desktop/tablet (no mobile app)
- Use Bootstrap RTL or equivalent stable CSS framework
- Configurable theme colors via settings file/Django admin
- Professional default color palette (enterprise-friendly)
- Clean, minimal CSS but polished appearance

## Form Design Standards
- Arabic labels for all form fields
- RTL form layouts with proper field alignment
- Validation messages in Arabic
- Use Django forms with proper error handling
- Consistent styling across all forms
- Proper field grouping and visual hierarchy

## Dashboard Layout
Must include these specific elements:
- Recent transactions timeline
- Income summary with trend visualization
- Four main cards: 
  - الصندوق (Cash)
  - الزبائن (Customers) 
  - الموردين (Suppliers)
  - الربح (Profit)
- Company and date range filtering
- Professional data visualization (Chart.js or server-side SVG)

## Navigation and User Experience
- Clear company context indicator
- Easy company switching for multi-company users
- Breadcrumb navigation in Arabic
- Consistent button placement and styling
- Loading states and user feedback
- Professional error handling and messaging

## Accessibility
- Proper Arabic screen reader support
- Keyboard navigation support
- High contrast ratios for professional use
- Clear visual hierarchy and typography
