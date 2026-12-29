# "Hey Gavva" without any key

A link opens the chat with the bot and writes the words into the box. **You press send yourself**, so nobody can use it to give the robot an order. No key, no password, nothing new to pay.

The form is from Telegram's own page (core.telegram.org/api/links, read on 30 December 2026): `https://t.me/NAME?text=WORDS` or `tg://resolve?domain=NAME&text=WORDS`. NAME is the name of the bot without @. It is not written here, because this folder is public. Not tried with the real bot.

**iPhone** (ten taps, once)
1. App "Shortcuts" > + > "Open URLs".
2. Address: `tg://resolve?domain=NAME&text=/today`
3. Name of the shortcut: `Gavva today`. Done.
4. Say: "Hey Siri, Gavva today". Telegram opens, `/today` stands in the box, press send.

**Own words:** put "Dictate Text" before "Open URLs", then "URL Encode", and take the encoded text behind `text=`. Name: `Gavva`. Say "Hey Siri, Gavva", speak, press send.

**Mac:** the same app "Shortcuts" is on the Mac; under the (i) of the shortcut a key combination can be set.

**Android:** a bookmark with `https://t.me/NAME?text=/today` on the home screen.

Good words to start with: `/today`, `/todo`, `/money`, `/keys`.
