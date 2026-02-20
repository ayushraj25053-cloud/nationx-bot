import discord
from discord import app_commands
import sqlite3
import os
import random
import time
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")

DB = "nationx.db"

# ================= DATABASE =================

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users(
        user_id INTEGER PRIMARY KEY,
        wallet INTEGER DEFAULT 1000,
        trust INTEGER DEFAULT 50,
        influence INTEGER DEFAULT 0,
        last_action INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()

init_db()

def get_user(uid):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    data = c.fetchone()
    conn.close()
    return data

def create_user(uid):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users(user_id) VALUES (?)", (uid,))
    conn.commit()
    conn.close()

# ================= BOT =================

intents = discord.Intents.default()
bot = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)

# ================= REGISTER =================

@tree.command(name="start")
async def start(interaction: discord.Interaction):
    create_user(interaction.user.id)
    await interaction.response.send_message("🎮 You joined NationX!")

# ================= PROFILE =================

@tree.command(name="profile")
async def profile(interaction: discord.Interaction):

    user = get_user(interaction.user.id)
    if not user:
        await interaction.response.send_message("Use /start first.")
        return

    embed = discord.Embed(title="📊 Political Profile", color=0x9b59b6)
    embed.add_field(name="💰 Wallet", value=user[1])
    embed.add_field(name="📈 Trust", value=f"{user[2]}%")
    embed.add_field(name="⚔ Influence", value=user[3])

    await interaction.response.send_message(embed=embed)

# ================= COOLDOWN CHECK =================

def cooldown_check(uid):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT last_action FROM users WHERE user_id=?", (uid,))
    last = c.fetchone()[0]

    now = int(time.time())
    if now - last < 300:
        conn.close()
        return False

    c.execute("UPDATE users SET last_action=? WHERE user_id=?", (now, uid))
    conn.commit()
    conn.close()
    return True

# ================= PUBLISH NEWS =================

@tree.command(name="publish")
@app_commands.describe(type="positive or negative")
async def publish(interaction: discord.Interaction, type: str):

    user = get_user(interaction.user.id)
    if not user:
        await interaction.response.send_message("Use /start first.")
        return

    if not cooldown_check(interaction.user.id):
        await interaction.response.send_message("⏳ Cooldown active (5 min).")
        return

    cost = 200
    if user[1] < cost:
        await interaction.response.send_message("Not enough money.")
        return

    trust_change = 5 if type == "positive" else -3
    influence_gain = random.randint(5,15)

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        UPDATE users
        SET wallet=wallet-?,
            trust=trust+?,
            influence=influence+?
        WHERE user_id=?
    """, (cost, trust_change, influence_gain, interaction.user.id))

    conn.commit()
    conn.close()

    embed = discord.Embed(title="📰 News Published", color=0x3498db)
    embed.add_field(name="Trust Change", value=trust_change)
    embed.add_field(name="Influence Gain", value=influence_gain)

    await interaction.response.send_message(embed=embed)

# ================= RALLY =================

@tree.command(name="rally")
async def rally(interaction: discord.Interaction):

    user = get_user(interaction.user.id)
    if not user:
        await interaction.response.send_message("Use /start first.")
        return

    if not cooldown_check(interaction.user.id):
        await interaction.response.send_message("⏳ Cooldown active (5 min).")
        return

    gain = random.randint(10,25)

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("UPDATE users SET influence=influence+? WHERE user_id=?",
              (gain, interaction.user.id))
    conn.commit()
    conn.close()

    await interaction.response.send_message(f"🎤 Rally success! +{gain} Influence")

# ================= SABOTAGE =================

@tree.command(name="sabotage")
async def sabotage(interaction: discord.Interaction, target: discord.Member):

    user = get_user(interaction.user.id)
    if not user:
        await interaction.response.send_message("Use /start first.")
        return

    if not cooldown_check(interaction.user.id):
        await interaction.response.send_message("⏳ Cooldown active (5 min).")
        return

    loss = random.randint(5,20)

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("UPDATE users SET trust=trust-? WHERE user_id=?",
              (loss, target.id))
    conn.commit()
    conn.close()

    await interaction.response.send_message(f"💣 {target.mention} lost {loss}% trust!")

# ================= LEADERBOARD =================

@tree.command(name="leaderboard")
async def leaderboard(interaction: discord.Interaction):

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT user_id, influence FROM users ORDER BY influence DESC LIMIT 5")
    top = c.fetchall()
    conn.close()

    desc = ""
    for i, (uid, inf) in enumerate(top, start=1):
        desc += f"{i}. <@{uid}> — {inf} Influence\n"

    embed = discord.Embed(title="🏆 Top Leaders", description=desc, color=0xf1c40f)
    await interaction.response.send_message(embed=embed)

# ================= READY =================

@bot.event
async def on_ready():
    await tree.sync()
    print("NationX Online")

bot.run(TOKEN)