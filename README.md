# Bloomora

Bloomora is an independent Telegram name-styling bot built with Python and the
Telegram Bot API. Its code, configuration, and data are separate from MoodBloom.

## Features

- 190+ individually listed combinations from 14 Unicode font styles and 14 frames
- Royal name designs
- 120+ copy-ready symbols and 120+ unique nickname ideas
- One-tap styling for suggested names
- Telegram inline copy buttons and paginated style browsing
- About, help, and usage instructions

Some Unicode styles may look different depending on the device or app displaying
them.

## Setup (Windows PowerShell)

1. Install Python 3.10 or newer.
2. Open PowerShell in the Bloomora folder and create a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and add your BotFather token to
   `TELEGRAM_BOT_TOKEN`. Keep `.env` private; it is excluded from Git.
5. Start the bot:

   ```powershell
   python bot.py
   ```

The bot uses long polling, so keep the process running while you use it.

## Tests

Run the built-in tests with:

```powershell
python -m unittest discover -s tests -v
```
