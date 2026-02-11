# Defense: Mitigations for Website Operators

Google Fonts tracking can be completely eliminated. Here are the approaches, ordered by effectiveness.

## 1. Self-host Google Fonts (recommended)

Download the font files and serve them from your own domain. The Referer header goes to your server, not Google's.

**Using google-webfonts-helper:**

Visit [gwfh.mranftl.com/fonts](https://gwfh.mranftl.com/fonts) to:
1. Select your fonts
2. Download the font files
3. Get the CSS with local paths

**Manual approach:**

```bash
# Download the font CSS
curl "https://fonts.googleapis.com/css2?family=Roboto:wght@400;700" -o roboto.css

# Download each font file referenced in the CSS
# Replace Google URLs with local paths
# Serve from your own /fonts/ directory
```

**Before (tracking):**
```html
<link href="https://fonts.googleapis.com/css2?family=Roboto" rel="stylesheet">
```

**After (no tracking):**
```html
<link href="/fonts/roboto.css" rel="stylesheet">
```

## 2. Add `referrerpolicy="no-referrer"` to font links

If you must use Google Fonts externally, strip the Referer header:

```html
<link href="https://fonts.googleapis.com/css2?family=Roboto"
      rel="stylesheet"
      referrerpolicy="no-referrer">
```

**Limitations:** Google still receives your visitors' IP addresses and User-Agents. The page URL is hidden, but per-user tracking via IP+UA correlation is still possible.

## 3. Set a Referrer-Policy header

Apply a site-wide referrer policy:

```
Referrer-Policy: no-referrer
```

Or more targeted:
```
Referrer-Policy: same-origin
```

This strips the Referer header for all cross-origin requests, including Google Fonts.

**In nginx:**
```nginx
add_header Referrer-Policy "same-origin" always;
```

**In Apache:**
```apache
Header always set Referrer-Policy "same-origin"
```

## 4. Use Content Security Policy to block external fonts

If your site doesn't need external fonts:

```
Content-Security-Policy: font-src 'self';
```

This blocks all external font loading, including Google Fonts. Fonts will fall back to system fonts or locally hosted alternatives.

## 5. Use system fonts

Consider whether you need Google Fonts at all. Modern system font stacks look good:

```css
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI",
                 system-ui, Roboto, "Helvetica Neue", Arial, sans-serif;
}
```

No external requests. No tracking. Fastest possible font loading.

## For end users

If you're a user (not a website operator), these browser-side mitigations help:

### LocalCDN / Decentraleyes

Browser extensions that replace requests to Google Fonts (and other CDNs) with local copies. The request never reaches Google.

- [LocalCDN](https://www.localcdn.org/) (recommended, actively maintained)
- [Decentraleyes](https://decentraleyes.org/)

### uBlock Origin custom rules

Add to your uBlock Origin filter list:

```
||fonts.googleapis.com^$third-party
||fonts.gstatic.com^$third-party
```

**Note:** This blocks Google Fonts entirely. Some sites may look different with fallback fonts.

### Firefox: Enhanced Tracking Protection (custom)

Firefox ETP doesn't block Google Fonts by default, but you can add custom exceptions via about:config or use the LocalCDN extension.

### Brave Browser

Brave allows Google Fonts by default. To block:
1. Visit `brave://adblock`
2. Add custom filter: `||fonts.googleapis.com^`

## Verification

After applying mitigations, verify with browser DevTools:

1. Open DevTools (F12) > Network tab
2. Filter by "fonts.google"
3. Browse your site
4. No requests should appear to `fonts.googleapis.com` or `fonts.gstatic.com`

Or use FontMirror itself to verify - run the proxy and confirm no font requests are logged for your domain.
