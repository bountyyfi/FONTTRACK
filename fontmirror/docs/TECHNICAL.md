# Technical Details

## How Google Fonts tracking works

### The two-phase loading process

When a website includes Google Fonts, the browser makes two types of requests:

1. **CSS API request** to `fonts.googleapis.com`
   ```
   GET /css2?family=Roboto:wght@400;700 HTTP/2
   Host: fonts.googleapis.com
   Referer: https://example.com/your-current-page
   User-Agent: Mozilla/5.0 ...
   ```
   This returns a CSS file containing `@font-face` declarations with URLs to the actual font files.

2. **Font file requests** to `fonts.gstatic.com`
   ```
   GET /s/roboto/v30/KFOmCnqEu92Fr1Mu4mxK.woff2 HTTP/2
   Host: fonts.gstatic.com
   Referer: https://example.com/your-current-page
   User-Agent: Mozilla/5.0 ...
   ```

**Both requests** include the Referer header, revealing the exact page URL.

### What Google receives

For every website using Google Fonts, Google's servers receive:

| Data point | Source | Example |
|---|---|---|
| Page URL | Referer header | `https://your-bank.com/accounts/overview` |
| IP address | TCP connection | `85.76.123.45` |
| Browser/OS | User-Agent header | `Mozilla/5.0 (Windows NT 10.0; Win64; x64)` |
| Timestamp | Server log | `2025-02-12T10:31:02Z` |
| Font requested | Request URL | `Roboto, weight 400/700` |

### Cross-site correlation

The combination of IP address + User-Agent creates a fingerprint that allows correlation across sites:

```
10:31:02  IP: 85.76.123.45  UA: Chrome/121  Page: medium.com/article-about-ai
10:31:15  IP: 85.76.123.45  UA: Chrome/121  Page: stackoverflow.com/questions/12345
10:32:01  IP: 85.76.123.45  UA: Chrome/121  Page: reddit.com/r/privacy/comments/abc
10:33:44  IP: 85.76.123.45  UA: Chrome/121  Page: bank.fi/accounts/overview
```

Same IP + same User-Agent + sequential timestamps = same user's browsing session.

### Why caching doesn't fully protect you

Chrome 86+ (2020) implemented cache partitioning. Font files cached from `site-a.com` won't be reused on `site-b.com`. This means:

- The **CSS API request** (phase 1) fires on **every page load** on every site
- Font files may be cached per-site, but Google already has the Referer from the CSS request
- The CSS response itself varies by User-Agent (Google serves different formats), so it's not effectively cacheable across browsers

### What this bypasses

Google Fonts tracking works despite:

- **Incognito/private browsing** - Referer headers are still sent
- **Ad blockers** - Google Fonts is not on standard ad-blocking lists (it's a "legitimate" resource)
- **Most privacy extensions** - unless specifically configured to block Google Fonts
- **Brave shields** (default settings) - Google Fonts is allowed by default
- **Firefox Enhanced Tracking Protection** - Google Fonts is not on the disconnect.me blocklist
- **Cookie consent banners** - no cookies are involved; no consent is requested
- **DNT (Do Not Track) header** - Google ignores it for fonts

### What FontMirror demonstrates

FontMirror doesn't do anything Google isn't already doing. It runs a local proxy that:

1. Watches for requests to Google Fonts servers
2. Extracts the same data Google's servers receive (Referer, IP, User-Agent)
3. Displays it on a dashboard

The only difference: you can see it happening.

### Google's own documentation

From [Google Fonts Privacy FAQ](https://developers.google.com/fonts/faq/privacy):

> "The Google Fonts API logs the details of the HTTP request, which includes the timestamp, requested URL, and all headers provided in connection with the request (including Referer)."

> "The Google Fonts API is designed to limit the collection, storage, and use of end-user data to what is needed to serve fonts efficiently."

They confirm receiving the Referer header. They frame it as necessary for "serving fonts efficiently." The Referer header, which reveals your full page URL, is not needed to serve a font file.
