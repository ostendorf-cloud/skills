// Content, all rights reserved. See NOTICE.

import { installStorageKey } from '../../shared/install'

// What this site and its documentation store beyond the text of the shared block. It is the slot
// of LegalLocalStorage on the privacy page. The German text is the binding one.
export const storageParagraphs = {
  'en-US': [
    `If you choose a way to install on the start page, your browser stores this choice in its local storage under the key "${installStorageKey}". On your next visit the start page shows this way again. The choice is not sent to our server. You can delete it in the settings of your browser.`,
    'This privacy policy also applies to the documentation of skills. There, your browser creates entries in its local storage on the first visit: the color scheme under "nuxt-color-mode", the addresses and titles of the pages you visited last, which the search offers you again, under "duxt:recent-pages", and a list of the notices you have closed under "duxt:announcements". If you use the search, your browser also stores the content of the documentation and a checksum of it, under keys that start with "content_". In the session storage the documentation uses the keys named above. These entries are not sent to our server. You can delete them in the settings of your browser. The documentation does not store the language, it is in the address of the page.',
  ],
  'de-DE': [
    `Wenn Sie auf der Startseite einen Installationsweg wählen, speichert Ihr Browser diese Wahl im lokalen Speicher unter dem Schlüssel „${installStorageKey}“. Beim nächsten Besuch zeigt die Startseite wieder diesen Weg. Die Wahl wird nicht an unseren Server gesendet. Sie können sie in den Einstellungen Ihres Browsers löschen.`,
    'Diese Datenschutzerklärung gilt auch für die Dokumentation von skills. Dort legt Ihr Browser schon beim ersten Aufruf Einträge im lokalen Speicher an: unter „nuxt-color-mode“ die Farbdarstellung, unter „duxt:recent-pages“ die Adressen und Titel der zuletzt besuchten Seiten, die Ihnen die Suche wieder anbietet, und unter „duxt:announcements“ eine Liste der Hinweise, die Sie geschlossen haben. Wenn Sie die Suche benutzen, speichert Ihr Browser außerdem den Inhalt der Dokumentation und eine Prüfsumme dazu, unter Schlüsseln, die mit „content_“ beginnen. Im Sitzungsspeicher verwendet die Dokumentation die oben genannten Schlüssel. Diese Einträge werden nicht an unseren Server gesendet. Sie können sie in den Einstellungen Ihres Browsers löschen. Die Sprache speichert die Dokumentation nicht, sie steht in der Adresse der Seite.',
  ],
}
