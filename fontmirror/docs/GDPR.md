# GDPR and Legal Context

## The German court ruling (January 2022)

**Court:** Landgericht (LG) Munich I
**Date:** 20 January 2022
**Case:** 3 O 17493/20
**Ruling:** Use of Google Fonts via external embedding violates GDPR

### Key findings

1. **IP address is personal data** under GDPR Article 4(1). The court confirmed that a dynamic IP address constitutes personal data when the website operator has the means to identify the user.

2. **Transmission to Google without consent is unlawful.** When a website embeds Google Fonts via `fonts.googleapis.com`, the user's IP address is transmitted to Google's servers (in the US) without the user's knowledge or consent.

3. **No legitimate interest.** The website operator argued "legitimate interest" (GDPR Article 6(1)(f)) as the legal basis. The court rejected this because Google Fonts can easily be self-hosted, meaning the data transmission to Google is not necessary.

4. **The user did not consent.** There was no cookie consent dialog covering Google Fonts, and the user had no opportunity to opt out before the font request was made. Font requests fire as soon as the page loads.

5. **Damages awarded.** The court awarded EUR 100 in damages to the plaintiff under GDPR Article 82 for the unauthorized disclosure of their IP address.

### Impact

The ruling triggered a wave of legal actions across Germany and Austria:

- Law firms sent mass warning letters to website operators using Google Fonts
- Estimated damages per violation: EUR 100-170
- Tens of thousands of German websites received warning letters in 2022-2023
- Many website operators switched to self-hosting as a result

## What Google Fonts actually collects

Google's own [Privacy FAQ](https://developers.google.com/fonts/faq/privacy) confirms:

> "The Google Fonts API logs the details of the HTTP request, which includes the timestamp, requested URL, and all headers provided in connection with the request (including Referer and User-Agent)."

This means Google receives:

| Data | GDPR classification | Source |
|---|---|---|
| IP address | Personal data (Art. 4(1)) | TCP connection |
| Page URL (Referer) | Behavioral data / browsing history | HTTP Referer header |
| Browser fingerprint (UA) | Pseudonymous identifier | User-Agent header |
| Timestamp | Metadata | Server log |

## GDPR analysis

### Legal basis assessment

For data transmission to Google via font requests:

1. **Consent (Art. 6(1)(a))** - Not obtained. No website asks consent before loading fonts. Font requests fire on page load before any consent dialog.

2. **Contract performance (Art. 6(1)(b))** - Not applicable. Loading a specific font from Google is not necessary to fulfill a contract with the user.

3. **Legal obligation (Art. 6(1)(c))** - Not applicable.

4. **Vital interests (Art. 6(1)(d))** - Not applicable.

5. **Legitimate interest (Art. 6(1)(f))** - Rejected by the Munich court. Self-hosting eliminates the need for data transmission to Google. The interest in using a convenient CDN does not outweigh the user's right to data protection.

6. **Public interest (Art. 6(1)(e))** - Not applicable.

**Result:** No valid legal basis exists for transmitting user data to Google through Google Fonts embedding.

### International transfer issues

Google Fonts servers are operated by Google LLC (US). Data transmission to the US raises additional concerns:

- **Schrems II** (CJEU, July 2020): Invalidated the EU-US Privacy Shield
- **EU-US Data Privacy Framework** (July 2023): New adequacy decision, but still contested
- Standard Contractual Clauses (SCCs) require supplementary measures for US transfers
- Google's own privacy practices have been challenged by multiple EU DPAs

### The Referer header problem

The Munich court focused on **IP address** transmission. But the **Referer header** adds another dimension:

- The Referer reveals the **exact page URL** the user is visiting
- This constitutes **browsing behavior data** under GDPR
- On 50%+ of all websites, Google receives a continuous feed of user browsing history
- This browsing data was never covered by any consent mechanism
- The combination of IP + browsing history + browser fingerprint enables per-user profiling

No GDPR case has yet specifically addressed the Referer header in the context of Google Fonts. This is a gap in the current legal analysis.

## Austrian DPA decisions

The Austrian Datenschutzbehörde (DSB) has issued several decisions supporting the Munich court's position:

- Google Analytics rulings (January 2022) established that IP address transfer to Google violates GDPR
- The reasoning applies equally to Google Fonts: unnecessary transfer of personal data to a US company
- Austrian DPA has been more aggressive than many EU counterparts on cross-border transfer issues

## Finnish context

- Finland applies the same GDPR as all EU member states
- **Tietosuojavaltuutetun toimisto** (Office of the Data Protection Ombudsman) is the supervisory authority
- **Traficom** oversees electronic communications
- Finnish DPA has been less active on Google Fonts specifically, but the Munich ruling and GDPR apply identically
- Finnish websites using Google Fonts are subject to the same legal requirements as German ones

## Recommendations for Finnish organizations

1. **Audit your websites** for Google Fonts usage (use FontMirror's scanner)
2. **Self-host fonts** to eliminate the data transfer entirely
3. **Document your legal basis** if you continue using Google Fonts externally
4. **Update privacy policies** to disclose Google Fonts data transmission
5. **Implement technical measures** (referrerpolicy, CSP) as interim steps

## References

- LG Munich I, 20.01.2022 - 3 O 17493/20
- CJEU, 16.07.2020 - C-311/18 (Schrems II)
- Google Fonts Privacy FAQ: https://developers.google.com/fonts/faq/privacy
- HTTP Archive Web Almanac 2024: Font usage statistics
- EU-US Data Privacy Framework adequacy decision, 10.07.2023
