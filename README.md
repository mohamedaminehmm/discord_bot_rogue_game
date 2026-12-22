# Tiny Delve — Discord Roguelike

A small turn-based Discord game built with Python and `discord.py`. Players move through a grid using Discord buttons while an NPC called **the Watcher** uses breadth-first search (BFS) to plan a shortest path toward them.

## Features
- `/adventure` starts a run.
- `/endrun` ends your run.
- Button controls: North, South, East, West, Wait and Use potion.
- Grid maze with walls, treasure, potion and exit.
- The Watcher plans around walls using BFS and moves once per player turn.
- Only the Discord user who started a run can control it.

## Requirements
- Python 3.10+
- A Discord application/bot
- A Discord test server

## 1. Create and invite the bot
1. Go to https://discord.com/developers/applications and create an application.
2. Open **Bot**, create/reset the token, and copy it. Keep it secret.
3. Open **OAuth2 → URL Generator**.
4. Select scopes `bot` and `applications.commands`.
5. Select bot permissions `Send Messages` and `Embed Links`.
6. Open the generated URL and invite the bot to your test server.

## 2. Install
Windows PowerShell:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Configure
Copy `.env.example` to `.env`, then set your token:
```env
DISCORD_TOKEN=your_real_bot_token
DISCORD_GUILD_ID=your_test_server_id
```
The guild ID is optional but recommended during development. Enable Developer Mode in Discord, right-click your test server and choose **Copy Server ID**.

Never commit `.env` or your bot token to GitHub.

## 4. Run
```bash
python main.py
```
In your Discord server, run `/adventure`. If you leave `DISCORD_GUILD_ID` blank, global slash-command registration can take longer to appear.

## How the NPC plans
The map is a grid. Walls are blocked cells. The Watcher runs BFS from its position toward the player's position, finds a shortest walkable route, and moves one tile along that route each turn. If adjacent to the player, it attacks for 2 HP.

This is intentionally a simple, explainable planning algorithm—not an LLM.

## Objective and map legend
Find 💎 in the top-right area, then reach 🚪 in the bottom-right corner. Avoid 👁️.
- 🧙 Player
- 👁️ Watcher
- ⬛ Wall
- 💎 Treasure
- 🧪 Potion
- 🚪 Exit
- ▫️ Empty floor

## Current limitations
- Active runs are stored in memory and reset if the bot restarts.
- The map is fixed and fully visible.
- There is one level and one NPC.
- The Watcher uses BFS without memory or advanced tactics.

## Good next improvements
1. Add SQLite persistence.
2. Generate random maps and validate that objectives are reachable.
3. Add fog of war and line-of-sight.
4. Give the NPC states: patrol, investigate, chase and search.
5. Add unit tests for BFS, collision and victory conditions.
6. Track wins, turns and completion times.

## Suggested GitHub description
> A turn-based Discord roguelike built with Python and discord.py. Players explore a grid-based dungeon using interactive buttons while a pursuing NPC uses BFS path planning to navigate around obstacles.
