---
name: generated-media
description: "Choose a capture or a generation tool and check consent, disclosure and cost. Use for image and video generation, product screenshots, narration, text to speech and voice cloning, including standalone requests."
license: Apache-2.0
---

# generated-media

- Whenever you can show the product with a real screenshot, use one.
- For a landing page hero, follow the screenshot requirement in `landing-page`.
- Choose a generation tool only when the task needs generated media.
- For generated images or video, prefer [Open Generative AI on the desktop](references/visuals.md) with a local model.
- For synthetic speech, prefer [local Chatterbox](references/speech.md).
- Before cloning a voice, get the speaker's explicit consent for the intended use, even if the user supplies a sample.
- Check disclosure requirements for the intended use, including [Article 50 of the EU AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng) where it applies.
- Resolve any uncertainty about consent or disclosure before proceeding.
- Mark synthetic speech wherever required.
- Before incurring any charge, check the current rate and estimate the total cost.
- Show the estimate to the user and ask them to approve a budget.
- Stop if approval is missing or the next request would exceed the remaining budget.

## Never

- Generate images or video depicting real people.
- Imitate another brand.
- Treat an API key as permission to spend.
- Switch silently to a paid service such as Higgsfield or ElevenLabs.

## Check

- Verify that the delivered audio retains all required marks and disclosures.
- Include previous charges and retries when checking the remaining budget.
