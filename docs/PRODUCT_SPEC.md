# Smart Expense Tracker --- Current Product & UI/UX Plan

**Document purpose:** Consolidated implementation brief for the current
agreed changes to Smart Expense Tracker.\
**Status:** Planning specification\
**Primary goal:** Improve navigation, settings, storage management,
branding, and startup experience while preserving the existing
application and data.

------------------------------------------------------------------------

## 1.1 Supported Platforms --- Windows and Android Only

The application must be built and maintained for **Windows desktop and
Android mobile only**.

-   **Windows:** Deliver a native-installable Windows application
    suitable for normal desktop use.
-   **Android:** Deliver an installable Android application suitable for
    phones.
-   Do not build or target iOS, macOS, Linux, or a general-purpose web
    application as separate supported products.
-   Reuse shared business logic and UI components where the existing
    technology stack allows, but implement platform-appropriate
    navigation and interactions.
-   The Windows experience should use the desktop sidebar layout.
-   The Android experience should use the mobile top bar, logo-triggered
    drawer, and bottom navigation described in this plan.
-   Verify packaging, installation, startup, storage handling, and data
    persistence independently on Windows and Android.
-   Do not assume that desktop storage paths, file permissions,
    notifications, or database behaviour work identically on Android.
    Use platform-appropriate APIs and permissions.
-   Keep platform-specific code isolated where necessary and document
    any differences.

**Platform acceptance requirement:** The delivered application must run
correctly on supported Windows and Android devices. Other platforms are
out of scope.

------------------------------------------------------------------------

## 1. Product Direction

Evolve Smart Expense Tracker into a polished, modern personal-finance
application.

### Visual direction

-   Retain the existing dark visual identity as the starting point.
-   Use a clean, uncluttered layout with consistent spacing and
    typography.
-   Use blue, purple, and cyan accents where appropriate.
-   Keep animations subtle, purposeful, and performant.
-   Ensure desktop and mobile experiences are deliberately designed
    rather than simply scaled versions of each other.

------------------------------------------------------------------------

## 2. Navigation and Layout

### 2.1 Desktop

Keep a persistent, collapsible left sidebar.

**Primary navigation** - Dashboard - Transactions - Analytics - Reports

**Financial Management** - Budgets - Recurring Expenses - Categories -
Savings Goals - Payment Methods

**Preferences** - Settings

**Bottom area** - User Profile - Logout

Additional desktop header actions: - Add Expense action at the top
right. - Notification icon, if notifications are implemented. -
Profile/avatar menu at the top right, if it fits the existing account
model.

The sidebar should support expanded and collapsed states. Clicking the
app logo may toggle the sidebar where appropriate.

### 2.2 Mobile

Use a dedicated mobile navigation layout.

**Top bar** - App logo and app name at the top left. - Tapping the logo
opens a slide-in navigation drawer. - Prominent **Add Expense** action
at the top right.

**Bottom navigation** 1. Dashboard 2. Transactions 3. Analytics 4.
Settings

Do not place Add Expense in the bottom navigation; keep it in the
top-right area as requested.

### 2.3 Mobile navigation drawer

The drawer opens when the user taps the logo.

Include: - Dashboard - Transactions - Analytics - Reports - Budgets -
Recurring Expenses - Categories - Savings Goals - Payment Methods -
Settings - User Profile - Logout

**Do not include:** - Help - Help & Support - Send Feedback - Feedback

Keep the drawer focused on actual application destinations and account
actions.

------------------------------------------------------------------------

## 3. Settings Information Architecture

Create a proper Settings area with clearly grouped sections. Avoid
putting every setting into one long, unstructured page.

### 3.1 Profile & Account

Potential options: - Profile name - Email/account details, if
supported - Profile picture, if supported - Account-related options
supported by the current authentication system

### 3.2 Customization

Customization is for the appearance and presentation of the app.

**Theme** - Light - Dark - System default

**Accent colour** - Blue - Purple - Green - Orange - Rose - Teal

**Display preferences** - Compact mode - Font size: Small, Medium,
Large - Enable/disable interface animations - Remember
expanded/collapsed sidebar state

**Dashboard layout** - Default - Compact - Custom, only if a genuine
configurable layout can be supported

**Regional formatting** - Date format: DD/MM/YYYY, MM/DD/YYYY,
YYYY-MM-DD - Number format: Indian or International - Currency display
preferences, while keeping the actual financial currency setting in
Financial Preferences if that separation is clearer

Do not add app-logo upload or logo-management controls to Customization.
The selected logo is an application branding decision, not a user
customization feature.

### 3.3 Financial Preferences

Potential options: - Default currency (INR as the current intended
default) - Monthly budget cycle - Financial year settings - Default
payment method - Other preferences that affect financial calculations
and display

### 3.4 Categories

-   Add category
-   Edit category
-   Delete category
-   Customize category name and icon
-   Prevent deletion from silently breaking historical transactions;
    define safe handling for categories already in use

### 3.5 Notifications

Potential alerts: - Budget limit warnings - Spending reminders - Monthly
summaries - Recurring expense reminders - Storage warnings

Allow users to configure notification preferences where supported.

### 3.6 Data & Privacy

Include: - Export data (CSV; PDF if implemented) - Restore backup -
Reset Application

#### Reset Application

Provide a dedicated destructive action that lets the user delete
financial entries and start fresh.

The reset should: - Show a clear confirmation dialog explaining what
will be deleted. - Require the user to type `DELETE ALL DATA` before
proceeding. - Require a final explicit confirmation. - Delete financial
records such as transactions and associated financial data. - Reset
dashboard totals, charts, and financial summaries. - Preserve account
credentials and application settings. - Preserve theme, accent colour,
and other appearance preferences. - Never run automatically. - Recommend
exporting a backup before reset.

Define the exact reset scope based on the existing database schema. Do
not delete unrelated account or application configuration data.

### 3.7 Storage Management

Provide a separate Storage Management section. Storage monitoring and
cleanup should not be confused with resetting financial data.

Include: - Storage usage overview - Database size and record count -
Backup file management - Temporary/cache data management - Export or
backup actions where supported - Clear Temporary Data action

Clearing temporary data must never delete transactions or other
financial records.

### 3.8 About

Potential options: - Application name - Application version -
Build/version information, if available - Developer information, if
appropriate

Do not add Help, Support, or Feedback options.

------------------------------------------------------------------------

## 4. Storage Monitoring and Warnings

Implement automatic storage monitoring.

### 4.1 Warning thresholds

Use these initial thresholds, configurable in code if needed:

  Usage              Status     Behaviour
  ------------------ ---------- -----------------------------------
  Below 75%          Normal     No warning
  75% to below 90%   Warning    Show a low-storage warning
  90% and above      Critical   Show a prominent critical warning

When usage drops below 70%, clear the warning state.

### 4.2 Where warnings appear

-   Dashboard: dismissible warning banner near the top.
-   Notifications: storage alert, if the notification system is
    available.
-   Settings → Storage Management: detailed usage and cleanup actions.

### 4.3 Warning behaviour

-   Check storage periodically and after significant data additions.
-   Trigger alerts when crossing a threshold; do not repeatedly show the
    same alert on every refresh.
-   Trigger a new alert if usage escalates from warning to critical.
-   Clear or update the alert when storage returns to a healthy level.
-   Never automatically delete financial records.
-   If a save fails due to storage limits, show an immediate,
    understandable error and preserve unsaved user input wherever
    technically possible.

### 4.4 Technical accuracy

Distinguish application-managed storage from device-wide storage.

Measure and display actual available information, such as: - Database
file size - Backup size - Attachment size, if attachments exist -
Cache/temporary data size - Browser or application storage quota, where
applicable

Do not display hardcoded or fabricated storage numbers. If the platform
cannot measure total device storage, explain that the figure represents
application-managed storage or the app's available quota.

------------------------------------------------------------------------

## 5. Branding --- Selected Logo

Use **Concept 2: Wallet + Analytics** as the selected Smart Expense
Tracker logo.

### Concept description

-   Wallet silhouette
-   Purple-to-blue gradient
-   Pie-chart graphic
-   Rising analytics bars
-   Modern, polished app-icon treatment

### Where to update the logo

-   Desktop application/sidebar
-   Mobile top bar
-   Mobile navigation drawer
-   Login screen, if present
-   Application icon/title-bar icon, where supported
-   Favicon, if the app has a web build

Maintain consistent proportions and use appropriate icon variants/sizes
for each placement. Ensure the logo remains legible at small sizes.

Do not build a user-facing logo-upload feature unless separately
requested.

------------------------------------------------------------------------

## 6. Startup Splash Screen and Animations

Replace user-visible technical startup text such as "Installing
packages", "Loading modules", or "Initializing database" with a branded
splash screen.

Developer logs may continue to show technical details; they should not
be exposed as the normal user-facing startup experience.

### 6.1 Splash screen design

-   Dark navy background
-   Selected Wallet + Analytics logo
-   Smart Expense app name
-   Short tagline, such as "Take control of your money."
-   Blue, purple, and cyan gradient accents
-   Clean, premium financial-app aesthetic

### 6.2 Animation sequence

1.  **Logo entrance:** Smooth scale-in and fade-in, with a subtle glow.
2.  **Brand reveal:** App name fades in after the logo.
3.  **Loading state:** Animated gradient progress indicator.
4.  **Optional decorative motion:** Subtle floating financial elements
    or a small chart-drawing animation. Keep these restrained.
5.  **Dashboard transition:** Fade or smoothly transition into the
    dashboard once initialization is complete.

### 6.3 Loading behaviour

-   Show the splash screen while the application genuinely initializes.
-   Use real progress information when available.
-   Do not show fabricated progress or claim initialization is complete
    before it is.
-   Do not add unnecessary startup delays.
-   Handle startup failures with a clear error state and retry option.
-   Preserve useful developer logs and error diagnostics.
-   Respect reduced-motion accessibility settings.
-   Ensure the splash screen disappears when the dashboard is actually
    ready.

### 6.4 Performance

-   Prefer lightweight CSS/native animations where appropriate.
-   Avoid unnecessary dependencies.
-   Avoid blocking the main UI thread.
-   Ensure animations work smoothly on desktop and mobile.

------------------------------------------------------------------------

## 7. Existing Dashboard

Preserve the current dashboard's core functionality: - Total Spent -
This Month - Average Daily Spend - Top Category - Monthly Spending
chart - Spending by Category chart

Improve layout and responsiveness as needed, but do not remove existing
working functionality without a clear reason.

Ensure dashboard figures and charts update correctly after: - Adding,
editing, or deleting transactions - Changing relevant financial
preferences - Resetting financial data

------------------------------------------------------------------------

## 8. Implementation Requirements

Before changing code:

1.  Inspect the existing project structure and identify the framework
    and startup architecture.
2.  Identify the current database schema and where financial records are
    stored.
3.  Identify the current routing/navigation implementation.
4.  Identify how the app is packaged and launched on Windows and how
    mobile is delivered.
5.  Identify the source of technical startup messages.
6.  Reuse existing components and dependencies where practical.

During implementation:

-   Preserve existing data and functionality.
-   Do not rebuild the application from scratch.
-   Do not introduce unnecessary dependencies.
-   Make settings persistent across application restarts.
-   Make navigation items functional, not decorative.
-   Use actual storage measurements.
-   Implement reset operations safely and transactionally where
    possible.
-   Confirm that desktop and mobile layouts both work.
-   Provide loading, empty, error, and confirmation states.
-   Keep developer diagnostics available without exposing technical logs
    to normal users.

------------------------------------------------------------------------

## 9. Suggested Implementation Order

1.  Inspect the existing architecture and document the relevant routes,
    database tables, and startup flow.
2.  Implement the Settings page and its sections.
3.  Implement Customization preferences and persistence.
4.  Implement Storage Management and accurate storage measurements.
5.  Implement storage warning thresholds and alert behaviour.
6.  Implement safe Reset Application flow.
7.  Update desktop navigation and sidebar.
8.  Implement mobile top bar, bottom navigation, and logo-triggered
    drawer.
9.  Replace the existing logo with the selected Wallet + Analytics
    concept.
10. Implement the branded splash screen and startup animations.
11. Test all existing and new features on desktop and mobile.
12. Verify data preservation, reset behaviour, storage warnings, and
    startup failure handling.

------------------------------------------------------------------------

## 10. Acceptance Checklist

### Platform scope

-   [ ] Windows is a supported desktop target.
-   [ ] Android is a supported mobile target.
-   [ ] iOS, macOS, Linux, and standalone web deployment are out of
    scope.

### Navigation

-   [ ] Desktop sidebar is collapsible.
-   [ ] Desktop Add Expense action is available at the top right.
-   [ ] Mobile logo is at the top left and opens the navigation drawer.
-   [ ] Mobile Add Expense action is at the top right.
-   [ ] Mobile bottom navigation contains Dashboard, Transactions,
    Analytics, and Settings.
-   [ ] Drawer contains the agreed financial sections and account
    actions.
-   [ ] No Help, Support, or Feedback entries appear.

### Settings

-   [ ] Settings sections are clearly grouped.
-   [ ] Customization options work and persist.
-   [ ] Financial Preferences are separate from visual customization.
-   [ ] Category management handles existing transaction references
    safely.
-   [ ] Data export and backup/restore work if shown as available.
-   [ ] Reset requires typed and final confirmation.
-   [ ] Reset deletes financial data but preserves account and app
    preferences.

### Storage

-   [ ] Storage figures are measured, not hardcoded.
-   [ ] Normal, warning, and critical thresholds work.
-   [ ] Warnings appear in the agreed locations.
-   [ ] Duplicate alerts are avoided.
-   [ ] Warnings clear when storage returns below the recovery
    threshold.
-   [ ] Temporary cleanup does not delete financial records.
-   [ ] Save failures caused by storage limits are handled clearly.

### Branding and Startup

-   [ ] Selected Wallet + Analytics logo is used consistently.
-   [ ] Technical startup messages are not shown to normal users.
-   [ ] Splash animation reflects actual initialization.
-   [ ] Startup errors have a retry path.
-   [ ] Animations are lightweight and respect reduced-motion settings.
-   [ ] Dashboard appears only when it is ready.

------------------------------------------------------------------------

**Guiding principle:** Make the application feel polished and dependable
without compromising financial data integrity, startup reliability, or
usability.
