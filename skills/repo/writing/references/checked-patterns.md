# Patterns the check finds

The German patterns are in `checked-patterns-german.md`.

## Both languages

| Pattern | Before | After |
|---|---|---|
| Dash as punctuation, also a spaced hyphen | The check fails — the file is missing. | The check fails because the file is missing. |
| Semicolon | It builds; then it tests. | It builds. Then it tests. |
| Exclamation mark | The release is out! | The release is out. |
| Emoji outside the places skill `readme` names | 🚀 Fast builds | Builds in 40 seconds |
| A list of bold labels with a colon | - **Fast:** builds in seconds | - A build takes 40 seconds. |
| Punctuation at the end of a heading | ## Install the tool: | ## Install the tool |
| Remains of a chat with a model | `oaicite`, `turn0search`, `utm_source=chatgpt` | (removed) |

## English

| Group | Forms | Do instead |
|---|---|---|
| Hype | seamless, effortless, powerful, blazing fast, lightning fast, cutting-edge, state-of-the-art, next-generation, world-class, best-in-class, industry-leading, enterprise-grade, game-changer, revolutionary, groundbreaking, innovative, transformative, supercharge, unleash, empower, elevate, robust, comprehensive, holistic, ever-evolving, fast-paced, take to the next level, look no further, say goodbye to, peace of mind | Say what it does, with a value a reader can check. |
| Stock words | delve, leverage, utilize, streamline, foster, showcase, bolster, garner, tapestry, testament, pivotal, crucial, paramount, meticulous, intricate, vibrant, multifaceted, myriad, plethora, deep dive, harness the | Use the plain word: use, show, important, many. |
| Condescending | simply, easily, obviously, of course | Remove the word. |
| Intensifiers | very, extremely, incredibly, truly, genuinely, honestly, literally, absolutely, highly, deeply, significantly, dramatically, basically, essentially, fundamentally, inherently | Remove it, or give the number it stands for. |
| Filler | in order to, it is worth noting, it is important to note, it should be noted, please note, at its core, at the end of the day, when it comes to, in today's, in a world where, in the world of, due to the fact that, the fact that, needless to say, it goes without saying, that being said, with that in mind, in terms of, a wide range of, whether you are, feel free to, let's, let me, here's what, dive in | Remove the phrase and start with the point. |
| Summary | in conclusion, in summary, to sum up, to summarize, all in all, all things considered, key takeaways, final thoughts | End on the last fact or the next step. |
| Connectives at the start | Moreover, Furthermore, Additionally, Consequently, Notably, Importantly, Interestingly, Ultimately, Overall, Indeed, In essence | Start with the next fact, or use and, but, so. |
| Fake contrast | not just X but Y, not only X but Y, isn't just, more than just, it's not X, it's Y | State Y alone. |
| No plain "is" | serves as a, stands as a, boasts, plays a key role | Say "is" or "has". |
| Tail in "-ing" | , ensuring, , allowing, , enabling, , making, , providing, , offering, , highlighting, , reducing, , improving | A second sentence, or "so" and the effect. |
| Vague source | studies show, research shows, experts agree, industry reports, widely used, widely regarded, trusted by | Name the source with a link, or remove the claim. |
| Stacked hedge | may potentially, could possibly, may or may not, can help to, helps to | Say what happens and when. |
| Reveal | The best part:, The catch:, The result:, The bottom line:, The truth? | One plain sentence. |
| Chat | I hope this helps, let me know if, great question, happy to help | Remove. |
| Title case | ## Getting Started With Local Development | ## Get started with local development |

Three rewrites:

- "It caches the result, ensuring fast builds." becomes "It caches the result. The second build takes 4 seconds."
- "It is not just a linter but a formatter." becomes "It lints and formats."
- "The gallery serves as a preview and boasts four layouts." becomes "The gallery is the preview. It has four layouts."

## What the check does not read

Code blocks, inline code, link targets, HTML tags and text in double quotes. A line with `wording-ok: <reason>` in a comment is exempt.
