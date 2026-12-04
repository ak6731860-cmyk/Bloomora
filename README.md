# Bloomora — Premium Name Studio

Bloomora is an independent Telegram name-styling bot built with Python and the
Telegram Bot API.

## Features

- **Stylish Studio** — send any name and get 29 collections: 23 frame themes
  plus 6 pure-font families. 228 distinct fonts, 1,600+ designs.
- **Name Boutique** — 230 premium names in 23 sections. Every name is one
  tap-to-copy button with its own font and frame.
- **Royal Frames** — your name in 12 crowned designs.
- **Symbol Vault** — 1,000+ symbols and emoji in 24 sections. Every symbol is
  its own button: tap one, copy only that one.
- **Kaomoji, Cute Combos, Bio Lines, Dividers** — one tap, one copy.
- **Cute Symbols** — a frame collection and a name section where words like
  moon, star, heart become symbols (☾ ✦ ♡).
- **Usernames** — 30 clean handle ideas from any name.
- **Surprise Me** — random signature name with its design.
- **Inline mode** — in any chat type `@YourBot Aria` and tap a design to send it.
  Turn it on once: BotFather -> /setinline -> choose the bot -> add a placeholder
  such as `Type a name...`.
- **My Saved** — switch on "Save mode" on any list, tap the designs you love,
  open them later from the menu (max 100 per user).
- **Name Card** — a premium picture of the name (Gold Noir, Rose Pearl, Midnight
  Violet) to share on Instagram or WhatsApp. Works for Hindi names too.
- **Welcome banner** — `/start` shows `assets/banner.png`. Put your own logo there
  (png or jpg) to replace it.
- **Hindi / English** — the 🌐 button or `/language`.
- **Admin broadcast** — see below.

Some Unicode styles may look different depending on the device or app.

## Commands

`/start`, `/help`, `/about`, `/language`, `/myid` work for everyone. `/stats` and
`/broadcast` are for admins (`ADMIN_IDS`). The bot publishes its own command
menu on start, so you do not need BotFather's /setcommands.

## Admin: broadcast to all users

1. Send `/myid` to the bot, copy your number.
2. Put it in `.env`: `ADMIN_IDS=123456789` (several admins: `111,222`).
3. Restart the bot. Then:
   - **Photo / video / file / any post:** send it to the bot, then reply to it
     with `/broadcast`.
   - **Text only:** `/broadcast Your update here`
4. You get a preview and a confirm button; tap **Send** and it goes to everyone.
   Users who blocked the bot are removed automatically.
- `/stats` shows active / blocked / total users.

Users are saved in `bloomora.db` the first time they message the bot.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env      # then paste your BotFather token into .env
python bot.py
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Files

- `bot.py` — Telegram UI and callbacks
- `names.py` — the 120 premium names and their per-name design assignment
- `cards.py` — name cards and the banner (Pillow); `fonts/` has the free fonts it uses
- `strings.py` — English and Hindi texts
- `users.py` / `broadcast.py` — user database and safe mass-sending
- `styles.py` — fonts, frames and collections
- `vaults.py` — symbols, kaomoji, bio lines, dividers, usernames
