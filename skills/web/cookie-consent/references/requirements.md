# Requirements in Germany

Checked on 2026-12-22. No legal advice. Law and guidance change: open the sources before relying on them.

## Requirements and sources

| Requirement | Source |
| --- | --- |
| Storing on or reading from the device needs consent, whether or not the data is personal. Exceptions: transmitting a message, or strictly necessary for a service the user expressly asked for | [TDDDG section 25](https://www.gesetze-im-internet.de/ttdsg/__25.html), DSK no. 26 |
| Consent comes before the access | DSK no. 36 |
| The user knows who accesses the device, how, why, for how long and whether third parties can | DSK no. 37 |
| Silence and preselected boxes are no consent, nor is scrolling | GDPR recital 32, EDPB 05/2020 no. 86 |
| Where a banner blocks content, refusing takes no more effort than accepting | DSK no. 48, 58 to 60 |
| Withdrawing is as easy as consenting, without a search through the privacy page | GDPR article 7(3), DSK no. 61 and 62 |
| The operator can prove consent. A cookie without an ID and a documented process are usually enough, old banner texts are kept | GDPR article 7(1), DSK no. 84 and 85 |
| No fixed period of validity. New consent when the processing changes considerably | EDPB 05/2020 no. 110 |

- GDPR: [Regulation (EU) 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- DSK: [guidance on digital services, version 1.2, November 2024](https://www.datenschutzkonferenz-online.de/media/oh/OH_Digitale_Dienste.pdf), by the German supervisory authorities
- EDPB 05/2020: [guidelines on consent](https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_202005_consent_en.pdf)
- EDPB 2/2023: [guidelines on the technical scope of article 5(3) of the ePrivacy Directive](https://www.edpb.europa.eu/system/files/documents/2024-10/edpb_guidelines_202302_technical_scope_art_53_eprivacydirective_v2_en_0.pdf)

## Is level 1 of skill `statistics` free of consent?

Not settled. No source above says so for every configuration.

- The DSK gives no general answer for audience measurement. An answer holds only for one exact configuration and purpose (no. 87 to 90).
- A script that reads device properties for a fingerprint is access to the device (DSK no. 24).
- One state authority regards the address and the user agent that a browser sends by itself as no access, and an analysis of local log files, without third parties, as usually possible without consent: [FAQ, March 2022](https://www.baden-wuerttemberg.datenschutz.de/faq-zu-cookies-und-tracking-2/), section 3.1. It is older than the guidelines below.
- The EDPB reads the rule more widely: a script that makes the browser send data can be access, and collecting headers or the visitor's address can be too (2/2023 no. 33, 43, 54 and 55). It adds that this does not always mean consent (no. 56).
- So counting from requests the server gets anyway is the safest form. A script that reports the page is less certain, even without cookies.
- A hash with a daily salt is not anonymous by itself: the same FAQ says that replacing an identifier with a hash is no anonymization. Treat it as personal data: it needs a legal basis and a place on the privacy page. Do not call level 1 "anonymous" on the site.

A change of the EU rules is in negotiation. The [Council position of October 2026](https://data.consilium.europa.eu/doc/document/ST-14756-2026-INIT/en/pdf) (document 14756/26) would free audience measurement from consent where it creates anonymous, aggregated information and the provider of the service, or someone on its behalf, carries it out. It is not law.

## What needs a lawyer

- Whether the exact configuration of level 1 is free of consent, and its legal basis.
- Whether a stored choice without an ID is enough proof: EDPB 05/2020 no. 108 asks for more than a correct configuration.
- The text of the banner and of the privacy page.
- The period after which the site asks again.
- A statistics server run by someone else, or outside the EU.
- Visitors from other countries, and sites for children.
