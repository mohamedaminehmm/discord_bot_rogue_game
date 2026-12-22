"""Tiny Delve: a button-controlled Discord roguelike with a BFS-planning NPC."""
import os
from collections import deque
from dataclasses import dataclass, field

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("DISCORD_GUILD_ID")

W, H, MAX_HP = 7, 7, 12
START, EXIT, TREASURE, POTION, GUARD_START = (0, 0), (6, 6), (6, 0), (0, 5), (6, 3)
WALLS = {
    (1, 1), (2, 1), (4, 1), (5, 1),
    (1, 3), (3, 3), (5, 3),
    (1, 5), (2, 5), (4, 5),
}
DIRS = {"North": (0, -1), "West": (-1, 0), "East": (1, 0), "South": (0, 1)}
games = {}


@dataclass
class Game:
    user_id: int
    player: tuple = START
    guard: tuple = GUARD_START
    hp: int = MAX_HP
    potions: int = 1
    treasure: bool = False
    turns: int = 0
    finished: bool = False
    log: list = field(default_factory=lambda: ["Find the 💎 treasure, then reach the 🚪 exit."])

    def say(self, message):
        self.log.append(message)
        self.log = self.log[-4:]


def walkable(p):
    x, y = p
    return 0 <= x < W and 0 <= y < H and p not in WALLS


def adjacent(p):
    x, y = p
    for dx, dy in DIRS.values():
        q = (x + dx, y + dy)
        if walkable(q):
            yield q


def bfs_first_step(start, goal):
    """BFS returns the first cell on a shortest route from start to goal."""
    queue = deque([start])
    first = {start: None}
    while queue:
        current = queue.popleft()
        if current == goal:
            break
        for nxt in adjacent(current):
            if nxt not in first:
                first[nxt] = nxt if current == start else first[current]
                queue.append(nxt)
    return first.get(goal)


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def draw(g):
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            p = (x, y)
            if p == g.player: symbol = "🧙"
            elif p == g.guard: symbol = "👁️"
            elif p == EXIT: symbol = "🚪"
            elif p == TREASURE and not g.treasure: symbol = "💎"
            elif p == POTION and g.potions: symbol = "🧪"
            elif p in WALLS: symbol = "⬛"
            else: symbol = "▫️"
            row.append(symbol)
        rows.append("".join(row))
    return "\n".join(rows)


def embed_for(g):
    e = discord.Embed(
        title="🗝️ Tiny Delve — Ruins of the Watcher",
        description=(
            f"**{'Run complete' if g.finished else 'Your turn'}**\n{draw(g)}\n\n"
            f"❤️ **HP:** {g.hp}/{MAX_HP}　🧪 **Potions:** {g.potions}　"
            f"💎 **Treasure:** {'Found' if g.treasure else 'Not found'}"
        ),
        color=discord.Color.dark_teal() if g.hp > 4 else discord.Color.dark_red(),
    )
    e.add_field(name="Objective", value="Collect 💎 at the top-right, then reach 🚪 at the bottom-right.", inline=False)
    e.add_field(name="Recent events", value="\n".join("• " + x for x in g.log[-4:]), inline=False)
    e.set_footer(text=f"Turn {g.turns} • The Watcher uses BFS to plan its route.")
    return e


def npc_turn(g):
    if g.finished:
        return
    if distance(g.guard, g.player) == 1:
        g.hp -= 2
        g.say("👁️ The Watcher attacks for **2 damage**!")
        if g.hp <= 0:
            g.hp, g.finished = 0, True
            g.say("💀 You were defeated. Use /adventure to try again.")
        return
    step = bfs_first_step(g.guard, g.player)
    if step is not None:
        g.guard = step
        g.say("👁️ The Watcher calculates a shortest route and advances.")


def finish_turn(g):
    g.turns += 1
    if g.player == TREASURE and not g.treasure:
        g.treasure = True
        g.say("💎 You found the ancient treasure!")
    if g.player == POTION and g.potions > 0:
        g.potions -= 1
        healed = min(4, MAX_HP - g.hp)
        g.hp += healed
        g.say(f"🧪 You picked up a potion and recovered **{healed} HP**.")
    if g.player == EXIT:
        if g.treasure:
            g.finished = True
            g.say("🏆 You escaped with the treasure. Victory!")
            return
        g.say("The exit is sealed. Find the 💎 first.")
    npc_turn(g)


class GameView(discord.ui.View):
    def __init__(self, game):
        super().__init__(timeout=1800)
        self.game = game

    async def act(self, interaction, action):
        g = self.game
        if interaction.user.id != g.user_id:
            return await interaction.response.send_message("This is not your run. Start your own with /adventure.", ephemeral=True)
        if g.finished:
            return await interaction.response.send_message("This run has ended. Use /adventure to play again.", ephemeral=True)

        if action in DIRS:
            dx, dy = DIRS[action]
            target = (g.player[0] + dx, g.player[1] + dy)
            if not walkable(target):
                g.say("You bump into a wall.")
            elif target == g.guard:
                g.hp -= 2
                g.say("You collide with the Watcher and take **2 damage**.")
                if g.hp <= 0:
                    g.hp, g.finished = 0, True
                    g.say("💀 You were defeated.")
            else:
                g.player = target
        elif action == "Wait":
            g.say("You wait and listen to the distant footsteps.")
        elif action == "Potion":
            if g.potions <= 0:
                return await interaction.response.send_message("You have no potions.", ephemeral=True)
            if g.hp == MAX_HP:
                return await interaction.response.send_message("Your health is already full.", ephemeral=True)
            g.potions -= 1
            healed = min(5, MAX_HP - g.hp)
            g.hp += healed
            g.say(f"You drink a potion and recover **{healed} HP**.")

        if not g.finished:
            finish_turn(g)

        view = None if g.finished else self
        if g.finished:
            for child in self.children:
                child.disabled = True
        await interaction.response.edit_message(embed=embed_for(g), view=view)

    @discord.ui.button(label="North", emoji="⬆️", style=discord.ButtonStyle.primary, row=0)
    async def north(self, i, b): await self.act(i, "North")

    @discord.ui.button(label="West", emoji="⬅️", style=discord.ButtonStyle.primary, row=1)
    async def west(self, i, b): await self.act(i, "West")

    @discord.ui.button(label="East", emoji="➡️", style=discord.ButtonStyle.primary, row=1)
    async def east(self, i, b): await self.act(i, "East")

    @discord.ui.button(label="South", emoji="⬇️", style=discord.ButtonStyle.primary, row=2)
    async def south(self, i, b): await self.act(i, "South")

    @discord.ui.button(label="Wait", emoji="⏳", style=discord.ButtonStyle.secondary, row=3)
    async def wait(self, i, b): await self.act(i, "Wait")

    @discord.ui.button(label="Use potion", emoji="🧪", style=discord.ButtonStyle.success, row=3)
    async def potion(self, i, b): await self.act(i, "Potion")

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True


class TinyDelve(commands.Bot):
    async def setup_hook(self):
        if GUILD_ID:
            guild = discord.Object(id=int(GUILD_ID))
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            print(f"Synced commands to test server {GUILD_ID}")
        else:
            await self.tree.sync()
            print("Synced global commands; they may take a little while to appear.")


bot = TinyDelve(command_prefix="!", intents=discord.Intents.default())


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")


@bot.tree.command(name="adventure", description="Start a new Tiny Delve roguelike run.")
async def adventure(interaction: discord.Interaction):
    g = Game(user_id=interaction.user.id)
    games[interaction.user.id] = g
    await interaction.response.send_message(embed=embed_for(g), view=GameView(g))


@bot.tree.command(name="endrun", description="End your current Tiny Delve run.")
async def endrun(interaction: discord.Interaction):
    g = games.get(interaction.user.id)
    if not g:
        return await interaction.response.send_message("No active run. Use /adventure.", ephemeral=True)
    g.finished = True
    g.say("You abandoned the expedition.")
    await interaction.response.send_message(embed=embed_for(g), ephemeral=True)


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing. Copy .env.example to .env and add your bot token.")
    bot.run(TOKEN)
