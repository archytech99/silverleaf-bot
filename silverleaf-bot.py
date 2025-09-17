import os
import random
import sqlite3
import asyncio
from collections import defaultdict

import discord
from discord.ext import commands, tasks
from discord import app_commands

# Intents
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

# Database setup
conn = sqlite3.connect("botdata.db")
c = conn.cursor()
c.execute("""
CREATE TABLE IF NOT EXISTS intro_channels (
    guild_id INTEGER PRIMARY KEY,
    channel_id INTEGER
)
""")
c.execute("""
CREATE TABLE IF NOT EXISTS welcome_channels (
    guild_id INTEGER PRIMARY KEY,
    channel_id INTEGER
)
""")
conn.commit()

# Track greeted users with cooldown per guild
responded_users = defaultdict(set)

# Greetings list
greetings = [
    "🌿 Welcome {user}, glad you joined SilverLeaf!",
    "✨ Hello {user}, make yourself at home!",
    "⚓ Ahoy {user}, welcome aboard SilverLeaf!",
    "🍃 Nice to see you, {user}! May your journey be calm and fun!",
    "🌟 Cheers {user}! SilverLeaf is brighter with you here!",
    "🪵 {user}, pull up a seat by the campfire and enjoy the guild vibes!",
    "🌊 {user}, may the winds of the sea bring fortune your way!",
    "🧭 Welcome {user}! Set your course for adventure with us.",
    "🐚 Well met, {user}! The tides have brought a new friend our way.",
    "🏴‍☠️ Hail {user}! Ready to chart new maps with the crew?",
    "⛵ All hands on deck! Welcome to the fleet, {user}!",
    "🌅 Fair winds and following seas, {user}. Welcome to SilverLeaf!",
    "🍂 A new leaf turns! Welcome to the grove, {user}.",
    "🌱 We're rooted in community. Thrive with us, {user}!",
    "🌸 {user} has bloomed in our garden! Welcome!",
    "🦌 The forest whispers a welcome, {user}. We're glad you heard it.",
    "☀️ Step into the sun-dappled clearing, {user}. You're home.",
    "🍻 A round for {user}! The tavern's always open here.",
    "🕯️ Come in from the cold, {user}. There's a warm spot by the hearth for you.",
    "📖 Pull up a chair, {user}. Your story is a welcome addition to our saga.",
    "🧙‍♂️ Well met, traveler {user}. Rest your feet and share your tales.",
    "🥧 Something's brewing, and it's not just the tea! Welcome, {user}!"
]

# Welcoming list
welcomes = [
    "🌿 A warm welcome to {user}! We’re excited to have you in SilverLeaf.",
    "✨ {user} has joined! Grab a mug and make yourself comfortable!",
    "⚔️ {user} has entered the guild hall! Ready for adventure?",
    "🌱 Welcome {user}! Don’t forget to introduce yourself in #introduce.",
    "🌊 The tides brought us {user}! May your stay be smooth sailing!",
    "🪵 Another log on the fire! Welcome to the crew, {user}!",
    "🧭 A new explorer arrives! Welcome to the guild, {user}.", 
    "🍻 Heard the news? {user} is here! Someone pour them a drink!",
    "🌟 The guild just got a little brighter. Welcome, {user}!",
    "🐦 A little bird told us someone awesome was joining. Welcome, {user}!",
    "📜 The chronicles of SilverLeaf gain a new hero. Write your story, {user}!",
    "🛡️ Hail, {user}! Your shield is welcome on our wall.",
    "🍃 The leaves whisper a welcome to {user}. Glad you're here!",
    "⚓ Anchor's aweigh! Welcome to the ship, {user}!",
    "🔥 The forge is lit for you, {user}. Welcome to SilverLeaf!",
    "🎶 The bard's next song will be about {user}'s arrival! Welcome!",
    "🏡 Make yourself at home, {user}! We're all family here.",
    "🤝 A hearty welcome to {user}! Don't be a stranger."
]

# Status rotation activities
activities = [
    discord.Game("Black Desert Online"),
    discord.Activity(type=discord.ActivityType.watching, name="the guild grow"),
    discord.Activity(type=discord.ActivityType.listening, name="Velia tavern songs"),
    discord.Activity(type=discord.ActivityType.competing, name="Node War Prep"),
    discord.Activity(type=discord.ActivityType.watching, name="the seas with SilverLeaf"),
    discord.CustomActivity("🌿 Join us in Velia Dock!")
]

async def _ungreet_later(guild_id, user_id, delay=86400):
    await asyncio.sleep(delay)
    responded_users[guild_id].discard(user_id)

# Bot
class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await self.tree.sync()

bot = MyBot()

# Helper functions
def set_intro_channel(guild_id: int, channel_id: int):
    c.execute("REPLACE INTO intro_channels (guild_id, channel_id) VALUES (?, ?)", (guild_id, channel_id))
    conn.commit()

def get_intro_channel(guild_id: int):
    c.execute("SELECT channel_id FROM intro_channels WHERE guild_id = ?", (guild_id,))
    row = c.fetchone()
    return row[0] if row else None

def remove_intro_channel(guild_id: int):
    c.execute("DELETE FROM intro_channels WHERE guild_id = ?", (guild_id,))
    conn.commit()

# Welcome channel helpers
def set_welcome_channel(guild_id: int, channel_id: int):
    c.execute("REPLACE INTO welcome_channels (guild_id, channel_id) VALUES (?, ?)", (guild_id, channel_id))
    conn.commit()

def get_welcome_channel(guild_id: int):
    c.execute("SELECT channel_id FROM welcome_channels WHERE guild_id = ?", (guild_id,))
    row = c.fetchone()
    return row[0] if row else None

def remove_welcome_channel(guild_id: int):
    c.execute("DELETE FROM welcome_channels WHERE guild_id = ?", (guild_id,))
    conn.commit()

# Events
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    rotate_status.start()  # start rotating bot status

@bot.event
async def on_message(message):
    if message.author.bot or message.guild is None:
        return

    channel_id = get_intro_channel(message.guild.id)
    if channel_id and message.channel.id == channel_id:
        guild_set = responded_users[message.guild.id]
        if message.author.id not in guild_set:
            guild_set.add(message.author.id)
            asyncio.create_task(_ungreet_later(message.guild.id, message.author.id, delay=86400))
            try:
                await message.channel.send(random.choice(greetings).format(user=message.author.mention))
            except discord.Forbidden:
                print("⚠️ Missing permission to send messages in intro channel.")
            except discord.HTTPException as e:
                print(f"⚠️ Failed to send message: {e}")

    await bot.process_commands(message)

@bot.event
async def on_member_join(member: discord.Member):
    channel_id = get_welcome_channel(member.guild.id)
    channel = member.guild.get_channel(channel_id) if channel_id else member.guild.system_channel

    if channel:
        try:
            await channel.send(random.choice(welcomes).format(user=member.mention))
        except discord.Forbidden:
            print("⚠️ Missing permission to send welcome messages.")
        except discord.HTTPException as e:
            print(f"⚠️ Failed to send welcome: {e}")

# Rotate bot status every 5 minutes
@tasks.loop(minutes=5)
async def rotate_status():
    await bot.change_presence(activity=random.choice(activities))

# Error handling
@bot.event
async def on_command_error(ctx, error):
    await ctx.send(f"⚠️ Error: {str(error)}")

# Slash Command Groups
guild_group = app_commands.Group(name="guild", description="Guild-related commands")
moderation_group = app_commands.Group(name="moderation", description="Moderation commands")

# Guild commands
@guild_group.command(name="setintrochannel", description="Set the channel for introductions")
@app_commands.checks.has_permissions(manage_guild=True)
async def setintrochannel(interaction: discord.Interaction, channel: discord.TextChannel):
    set_intro_channel(interaction.guild.id, channel.id)
    await interaction.response.send_message(f"✅ Introduction channel set to {channel.mention}")

@guild_group.command(name="removeintrochannel", description="Remove the introduction channel setting")
@app_commands.checks.has_permissions(manage_guild=True)
async def removeintrochannel(interaction: discord.Interaction):
    remove_intro_channel(interaction.guild.id)
    await interaction.response.send_message("❌ Introduction channel has been cleared. Auto-replies disabled.")

@guild_group.command(name="setwelcomechannel", description="Set the channel for welcomes")
@app_commands.checks.has_permissions(manage_guild=True)
async def setwelcomechannel(interaction: discord.Interaction, channel: discord.TextChannel):
    set_welcome_channel(interaction.guild.id, channel.id)
    await interaction.response.send_message(f"✅ Welcome channel set to {channel.mention}")

@guild_group.command(name="removewelcomechannel", description="Remove the welcome channel setting")
@app_commands.checks.has_permissions(manage_guild=True)
async def removewelcomechannel(interaction: discord.Interaction):
    remove_welcome_channel(interaction.guild.id)
    await interaction.response.send_message("❌ Welcome channel has been cleared. Default system channel will be used.")

@guild_group.command(name="showchannels", description="Show current intro and welcome channel settings")
async def showchannels(interaction: discord.Interaction):
    intro_id = get_intro_channel(interaction.guild.id)
    welcome_id = get_welcome_channel(interaction.guild.id)

    intro_channel = interaction.guild.get_channel(intro_id) if intro_id else None
    welcome_channel = interaction.guild.get_channel(welcome_id) if welcome_id else None

    intro_text = intro_channel.mention if intro_channel else "❌ Not set"
    welcome_text = welcome_channel.mention if welcome_channel else "❌ Not set (defaults to system channel)"

    await interaction.response.send_message(
        f"📋 **Channel Settings**\n"
        f"• Introduction Channel: {intro_text}\n"
        f"• Welcome Channel: {welcome_text}"
    )

@guild_group.command(name="setstatus", description="Set a custom bot status")
@app_commands.checks.has_permissions(manage_guild=True)
async def setstatus(interaction: discord.Interaction, status_type: str, *, message: str):
    """Set the bot's activity status. status_type: playing, watching, listening, competing, custom"""
    status_type = status_type.lower()
    activity = None

    if status_type == "playing":
        activity = discord.Game(message)
    elif status_type == "watching":
        activity = discord.Activity(type=discord.ActivityType.watching, name=message)
    elif status_type == "listening":
        activity = discord.Activity(type=discord.ActivityType.listening, name=message)
    elif status_type == "competing":
        activity = discord.Activity(type=discord.ActivityType.competing, name=message)
    elif status_type == "custom":
        activity = discord.CustomActivity(message)

    if activity:
        await bot.change_presence(activity=activity)
        await interaction.response.send_message(f"✅ Status set to {status_type.capitalize()} {message}")
    else:
        await interaction.response.send_message("⚠️ Invalid status type. Use: playing, watching, listening, competing, custom.")

# Role Management
@guild_group.command(name="addrole", description="Add a role to a member")
@app_commands.checks.has_permissions(manage_roles=True)
async def addrole(interaction: discord.Interaction, member: discord.Member, role: discord.Role):
    await member.add_roles(role)
    await interaction.response.send_message(f"✅ Added {role.name} to {member.display_name}.")

@guild_group.command(name="removerole", description="Remove a role from a member")
@app_commands.checks.has_permissions(manage_roles=True)
async def removerole(interaction: discord.Interaction, member: discord.Member, role: discord.Role):
    await member.remove_roles(role)
    await interaction.response.send_message(f"❌ Removed {role.name} from {member.display_name}.")

# Moderation commands
@moderation_group.command(name="kick", description="Kick a member")
@app_commands.checks.has_permissions(kick_members=True)
async def kick(interaction: discord.Interaction, member: discord.Member, reason: str = None):
    await member.kick(reason=reason)
    await interaction.response.send_message(f"👢 Kicked {member.display_name}.")

@moderation_group.command(name="ban", description="Ban a member")
@app_commands.checks.has_permissions(ban_members=True)
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = None):
    await member.ban(reason=reason)
    await interaction.response.send_message(f"🔨 Banned {member.display_name}.")

# Add groups to tree
bot.tree.add_command(guild_group)
bot.tree.add_command(moderation_group)

# Run the bot
from dotenv import load_dotenv
load_dotenv()
bot.run(os.getenv("DISCORD_TOKEN"))