# Patterns of generated prose

The patterns that make a text read generated, with a rewrite each. The first part needs a reader. The second part is what `task check:wording` finds.

A rewrite never swaps one stock word for another. It replaces the sentence with the fact that the sentence stood in for. When there is no such fact, the sentence goes.

## Patterns that need a reader

| Pattern | Before | After |
|---|---|---|
| A sentence that fits any product | Releases without the hassle. | One command opens the release pull request. |
| A claim that a mechanism exists | The entry types decide the version. | A feat bumps the minor version, a fix the patch version. |
| A vague actor | A command checks the setup. | `app check` tests the configuration and the token. |
| A caption in place of a name | A small app.yaml and the commands that check it | `app.yaml` |
| An adjective nobody can measure | A small, fast binary | One 9 MB binary without a runtime |
| A sentence without a verb | One file. No server. | The tool reads one file and needs no server. |
| Three items where one counts | Use it, change it and share it. | The Apache License 2.0 allows use, changes and redistribution. |
| Two nouns where one says it | the rules and conventions of the project | the rules of the project |
| A range that spans nothing | from commits to Helm charts | 41 skills in 12 groups |
| A second name for the same thing | The runner starts a job. The agent reports it. | The runner starts a job and reports it. |
| A thing that acts like a person | The cache decides what to keep. | The server keeps an entry for 60 seconds. |
| A sentence that announces | This page explains how to install the tool. | Install the tool with `mise use app`. |
| A closing sentence that sums up | With these steps the setup is complete and ready. | Open `http://localhost:8080`. The page shows the version. |
| A closing sentence that judges | This keeps the history clean. | (removed) |
| A heading that teases | The hidden cost of caching | Memory use of the cache |
| A slogan in two beats | Install once, loaded when needed | A skill loads when a task matches it |
| A question the text answers itself | Why a file? Because a file can be reviewed. | A file can be reviewed in a pull request. |
| A hedge on every fact | This can sometimes lead to slower builds. | The first build takes 40 seconds longer. |
| Every paragraph of the same shape | claim, support, takeaway, three times | Vary by what each part needs to say. |

## Patterns the check finds

### Both languages

| Pattern | Before | After |
|---|---|---|
| Dash as punctuation, also a spaced hyphen | The check fails — the file is missing. | The check fails because the file is missing. |
| Semicolon | It builds; then it tests. | It builds. Then it tests. |
| Exclamation mark | The release is out! | The release is out. |
| Emoji outside the places skill `readme` names | 🚀 Fast builds | Builds in 40 seconds |
| A list of bold labels with a colon | - **Fast:** builds in seconds | - A build takes 40 seconds. |
| Punctuation at the end of a heading | ## Install the tool: | ## Install the tool |
| Remains of a chat with a model | `oaicite`, `turn0search`, `utm_source=chatgpt` | (removed) |

### English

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

### German

| Gruppe | Formen | Stattdessen |
|---|---|---|
| Werbung | nahtlos, mühelos, revolutionär, bahnbrechend, innovativ, leistungsstark, hochmodern, modernste, zukunftssicher, erstklassig, Gamechanger, ganzheitlich, umfassend, robust, blitzschnell, kinderleicht, einzigartig, entfesseln, aufs nächste Level, im Handumdrehen, vielfältige Möglichkeiten, integraler Bestandteil | Sag, was es tut, mit einem Wert, den man prüfen kann. |
| Herablassend | ganz einfach, einfach nur, selbstverständlich, natürlich, spielend | Streich das Wort. |
| Verstärker | sehr, extrem, äußerst, unglaublich, enorm, maßgeblich, signifikant, erheblich, grundlegend, im Grunde | Streich es, oder nenne die Zahl. |
| Füllwendungen | es ist wichtig zu beachten, bitte beachte, in der heutigen, heutzutage, im Kern, am Ende des Tages, wenn es um X geht, eine Vielzahl von, grundsätzlich gilt, nicht zuletzt, spielt eine wichtige Rolle, zeichnet sich durch X aus, lass uns, tauche ein | Beginne mit der Aussage. |
| Fazit | zusammenfassend, abschließend, alles in allem, letztendlich, schlussendlich, unterm Strich | Ende mit der letzten Tatsache oder dem nächsten Schritt. |
| Überleitung am Satzanfang | Darüber hinaus, Des Weiteren, Ferner, Zudem, Überdies | Beginne mit der nächsten Tatsache. |
| Scheinkontrast | nicht nur X, sondern Y, mehr als nur | Schreib nur Y. |
| Wörtlich übersetzt | macht Sinn, in 2026 | ist sinnvoll, 2026 |
| Vage Quelle | Studien zeigen, Experten empfehlen, weit verbreitet | Nenne die Quelle mit Link. |
| Gestapelte Einschränkung | kann möglicherweise, könnte eventuell | Sag, was wann passiert. |
| Förmliche Anrede | Sie, Ihnen, Ihr, Ihre im Satz, außer in Texten aus `FORMAL_KEYS` | du, dir, dein |
| Chat | Ich hoffe, das hilft, Gute Frage | Streichen. |

Zwei Umformungen:

- "Die Einrichtung gelingt nahtlos und im Handumdrehen." wird zu "Die Einrichtung braucht zwei Befehle."
- "Darüber hinaus können Sie den Token ändern." wird zu "Du änderst den Token unter Einstellungen."

## What the check does not read

Code blocks, inline code, link targets, HTML tags and text in double quotes. A line with `wording-ok: <reason>` in a comment is exempt.

`FORMAL_KEYS` in `scripts/check_wording.py` maps a JSON locale file to top-level keys. The check allows "Sie" inside these keys and still applies every other rule. The owner decides for each text whether it keeps or gets the formal address, and a comment at the entry names the texts. A new text under a listed key also passes, so ask the owner before writing it with "Sie".
