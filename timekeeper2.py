import discord
from discord.ext import commands, tasks
import logging
from dotenv import load_dotenv
import os
import json
from datetime import datetime, timedelta
import pytz
import random
# ---------------- ENV & LOGGING ----------------
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

handler = logging.FileHandler(filename="discord.log", encoding="utf-8", mode="w")

intents = discord.Intents.all()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ---------------- CONFIG ----------------
# RP Time
DATA_FILE = "time.json"
ADMIN_ROLE_ID = 1320485868426891284
TIMEZONE = pytz.timezone("US/Eastern")
RP_DAYS_PER_IRL_DAY = 52.14
RP_HOURS_PER_IRL_MINUTE = RP_DAYS_PER_IRL_DAY / 24 / 60

# Tickets
GENERAL_SUPPORT_ROLE_ID = 1317598188886163529
REPORT_STAFF_ROLE_ID = 1397450856865071104
GENERAL_SUPPORT_CHANNEL_ID = 1456091482359337062
REPORT_STAFF_CHANNEL_ID = 1456091536960782470
tickets = {}

# Moderation
MOD_ROLE_ID = 1320485868426891284
PUNISHMENT_LOG_CHANNEL_ID = 1385292334102479038

# Welcome / Birthdays
WELCOME_CHANNEL_ID = 1303507479417589772
BIRTHDAY_ROLE_ID = 1404123257027952742
BIRTHDAY_CHANNEL_ID = 1303507479417589772

# Dad Jokes
DAD_JOKES = [
    "I'm reading a book about anti-gravity. It's impossible to put down!",
    "Why did the scarecrow win an award? Because he was outstanding in his field.",
    "I would tell you a joke about construction, but I'm still working on it.",
    "Why don’t skeletons fight each other? They don’t have the guts.",
    "I only know 25 letters of the alphabet. I don't know y.",
    "Why did the math book look sad? Because it had too many problems.",
    "I used to hate facial hair...but then it grew on me.",
    "I asked my dog what's two minus two. He said nothing.",
    "What do you call cheese that isn't yours? Nacho cheese.",
    "I'm on a seafood diet. I see food and I eat it.",
    "Why can't you hear a pterodactyl go to the bathroom? Because the 'P' is silent.",
    "I told my wife she was drawing her eyebrows too high. She looked surprised.",
    "I would tell you a joke about an elevator, but it's an uplifting experience.",
    "Why did the coffee file a police report? It got mugged.",
    "I told my computer I needed a break, and now it won't stop sending me Kit-Kats.",
    "Why did the tomato turn red? Because it saw the salad dressing.",
    "Why don't some couples go to the gym? Because some relationships don't work out.",
    "I wanted to be a baker, but I couldn't make enough dough.",
    "Why did the bicycle fall over? Because it was two-tired.",
    "What do you call a factory that makes good products? A satisfactory."
]

# Events
EVENTS_FILE = "events.json"
TIME_ZONE = "US/Eastern"

# ---------------- DATA HANDLING ----------------
def load_time_data():
    if not os.path.exists(DATA_FILE):
        return {"datetime": "2030-01-01T00:00:00", "frozen": False}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_time_data():
    with open(DATA_FILE, "w") as f:
        json.dump(time_data, f, indent=4)

time_data = load_time_data()

def get_rp_time():
    return datetime.fromisoformat(time_data["datetime"])

def set_rp_time(dt):
    time_data["datetime"] = dt.isoformat()
    save_time_data()

def is_admin(ctx):
    return any(role.id == ADMIN_ROLE_ID for role in ctx.author.roles)

def has_mod_role(ctx):
    return any(role.id == MOD_ROLE_ID for role in ctx.author.roles)

# ---------------- TIME ADVANCEMENT ----------------
@tasks.loop(seconds=60)
async def advance_time():
    if time_data["frozen"]:
        return
    new_time = get_rp_time() + timedelta(hours=RP_HOURS_PER_IRL_MINUTE)
    set_rp_time(new_time)

# ---------------- COMMANDS ----------------
@bot.command()
async def date(ctx):
    rp_time = TIMEZONE.localize(get_rp_time())
    embed = discord.Embed(
        title="🕐 Political Timeline",
        description="**Live Political Calendar**",
        color=discord.Color.blue()
    )
    embed.add_field(name="📅 Current Date", value=rp_time.strftime("%B %d, %Y"), inline=False)
    embed.add_field(name="🕒 Current Time", value=rp_time.strftime("%H:%M"), inline=False)
    embed.add_field(name="🌍 Time Zone", value="US/Eastern", inline=False)
    embed.add_field(
        name="⚡ Acceleration",
        value=f"{RP_DAYS_PER_IRL_DAY} RP days per real day\n(1 RP hour ≈ 69.0 sec IRL)",
        inline=False
    )
    await ctx.send(embed=embed)

@bot.command()
async def setdate(ctx, date: str, time: str):
    if not is_admin(ctx):
        await ctx.send("❌ You do not have permission.")
        return
    try:
        new_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    except ValueError:
        await ctx.send("❌ Format: `!setdate YYYY-MM-DD HH:MM`")
        return
    set_rp_time(new_dt)
    await ctx.send(f"✅ RP date & time updated to {new_dt.strftime('%B %d, %Y %H:%M')}")

@bot.command()
async def freeze(ctx):
    if not is_admin(ctx):
        await ctx.send("❌ You do not have permission.")
        return
    time_data["frozen"] = True
    save_time_data()
    await ctx.send("⏸️ RP time frozen.")

@bot.command()
async def unfreeze(ctx):
    if not is_admin(ctx):
        await ctx.send("❌ You do not have permission.")
        return
    time_data["frozen"] = False
    save_time_data()
    await ctx.send("▶️ RP time resumed.")

# ---------------- TICKET SYSTEM ----------------
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # DM handling
    if isinstance(message.channel, discord.DMChannel):
        user_id = message.author.id
        if user_id not in tickets:
            embed = discord.Embed(
                title="👋 Hello!",
                description=(
                    "Thank you for contacting the **SUSA Support Team**.\n"
                    "A staff member will assist you shortly.\n\n"
                    "**Please select a category by typing it exactly:**\n"
                    "- General Support\n"
                    "- Partnership\n"
                    "- Report a Staff Member"
                ),
                color=discord.Color.blue()
            )
            await message.channel.send(embed=embed)
            tickets[user_id] = {"stage": "category"}
            return

        if tickets[user_id]["stage"] == "category":
            category = message.content.strip().lower()
            if category not in ["general support", "partnership", "report a staff member"]:
                await message.channel.send("❌ Invalid category. Please type one of the listed options.")
                return
            tickets[user_id]["category"] = category
            tickets[user_id]["stage"] = "issue"
            await message.channel.send("✅ Thank you! Please state the issue you want assistance with.")
            return

        if tickets[user_id]["stage"] == "issue":
            category = tickets[user_id]["category"]
            channel_id = GENERAL_SUPPORT_CHANNEL_ID if category in ["general support", "partnership"] else REPORT_STAFF_CHANNEL_ID
            log_channel = bot.get_channel(channel_id)
            if log_channel:
                embed = discord.Embed(
                    title=f"💬 Ticket from {message.author}",
                    description=message.content,
                    color=discord.Color.green()
                )
                embed.set_footer(text=f"Category: {category.title()} | User ID: {user_id}")
                # Ping staff roles
                if category in ["general support", "partnership"]:
                    await log_channel.send(f"<@&{GENERAL_SUPPORT_ROLE_ID}>", embed=embed)
                else:
                    await log_channel.send(f"<@&{REPORT_STAFF_ROLE_ID}>", embed=embed)
                await message.channel.send("✅ Your message has been sent to the staff.")
            return

    await bot.process_commands(message)

@bot.command()
async def reply(ctx, user_id: int, *, reply_message: str):
    member = bot.get_user(user_id)
    if not member:
        await ctx.send("❌ Invalid user ID.")
        return
    if not any(role.id in [GENERAL_SUPPORT_ROLE_ID, REPORT_STAFF_ROLE_ID] for role in ctx.author.roles):
        await ctx.send("❌ You do not have permission to reply.")
        return
    embed = discord.Embed(
        title=f"📩 Reply from {ctx.author.display_name}",
        description=reply_message,
        color=discord.Color.blue()
    )
    await member.send(embed=embed)
    await ctx.send(f"✅ Message sent to {member}.")

@bot.command()
async def close_ticket(ctx, user_id: int):
    member = bot.get_user(user_id)
    if not member:
        await ctx.send("❌ Invalid user ID.")
        return
    if not any(role.id in [GENERAL_SUPPORT_ROLE_ID, REPORT_STAFF_ROLE_ID] for role in ctx.author.roles):
        await ctx.send("❌ You do not have permission to close tickets.")
        return
    embed = discord.Embed(
        title="🎟 Ticket Closed",
        description=f"Your ticket has been marked as resolved by {ctx.author.mention}.\n"
                    "If you would like to reopen it, send another message.",
        color=discord.Color.red()
    )
    await member.send(embed=embed)
    tickets.pop(user_id, None)
    await ctx.send(f"✅ Ticket for {member} closed.")

# ---------------- DAD JOKE ----------------
@bot.command()
async def dadjoke(ctx):
    joke = random.choice(DAD_JOKES)
    embed = discord.Embed(title="😂 Dad Joke", description=joke, color=discord.Color.purple())
    await ctx.send(embed=embed)

# ---------------- MODERATION ----------------
def parse_duration(time_str):
    try:
        unit = time_str[-1].lower()
        value = int(time_str[:-1])
        if value <= 0:
            return None
        if unit == "s": return timedelta(seconds=value)
        if unit == "m": return timedelta(minutes=value)
        if unit == "h": return timedelta(hours=value)
        if unit == "d": return timedelta(days=value)
    except: return None
    return None

async def log_punishment(ctx, action_type, member, reason, duration=None):
    log_channel = ctx.guild.get_channel(PUNISHMENT_LOG_CHANNEL_ID)
    if not log_channel:
        return
    embed = discord.Embed(title=action_type, color=discord.Color.red(), timestamp=datetime.utcnow())
    embed.add_field(name="👤 Member", value=member.mention, inline=False)
    if duration: embed.add_field(name="⏱ Duration", value=str(duration), inline=True)
    embed.add_field(name="📄 Reason", value=reason, inline=False)
    embed.set_footer(text=f"Action taken by {ctx.author}", icon_url=ctx.author.display_avatar.url)
    await log_channel.send(embed=embed)

async def punish(ctx, member, action, duration=None, reason="No reason provided"):
    if member.guild_permissions.administrator or ctx.guild.me.top_role <= member.top_role:
        await ctx.send("❌ Cannot perform action on this member.")
        return
    if action == "timeout": await member.timeout(duration, reason=reason)
    if action == "kick": await member.kick(reason=reason)
    if action == "ban": await member.ban(reason=reason)
    await log_punishment(ctx, action.capitalize(), member, reason, duration)

@bot.command()
async def timeout(ctx, member: discord.Member, duration: str, *, reason="No reason provided"):
    if not has_mod_role(ctx): return await ctx.send("❌ You do not have permission.")
    delta = parse_duration(duration)
    if not delta: return await ctx.send("❌ Invalid format. Use 30m, 2h, 1d.")
    await punish(ctx, member, "timeout", delta, reason)
    await ctx.send(f"✅ {member.mention} timed out for {duration}.")

@bot.command()
async def kick(ctx, member: discord.Member, *, reason="No reason provided"):
    if not has_mod_role(ctx): return await ctx.send("❌ You do not have permission.")
    await punish(ctx, member, "kick", reason=reason)
    await ctx.send(f"✅ {member.mention} kicked.")

@bot.command()
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    if not has_mod_role(ctx): return await ctx.send("❌ You do not have permission.")
    await punish(ctx, member, "ban", reason=reason)
    await ctx.send(f"✅ {member.mention} banned.")

@bot.command()
async def purge(ctx, amount: int):
    # Check if user has the mod role
    if not any(role.id == MOD_ROLE_ID for role in ctx.author.roles):
        await ctx.send("❌ You do not have permission to use this command.", delete_after=5)
        return

    if amount <= 0:
        await ctx.send("❌ Please specify a valid number of messages to delete.", delete_after=5)
        return

    # +1 to also delete the command message itself
    await ctx.channel.purge(limit=amount + 1)

    confirmation = await ctx.send(f"🧹 Deleted **{amount}** messages.")
    await confirmation.delete(delay=5)

# ---------------- WELCOME ----------------
@bot.event
async def on_member_join(member):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if not channel:
        return

    user_ping = "<@852745057021722654>"

    message = (
        f"{user_ping}\n\n"
        f"👋 Welcome to the Server!\n"
        f"Hello {member.mention}, welcome to our SUSA!\n"
        f"Please check the rules, create your character, and enjoy your stay!"
    )

    await channel.send(message)
# ---------------- DEPORT ----------------
@bot.command()
async def deport(ctx, member: discord.Member):
    message = (
        f"🚨 **DEPORTATION NOTICE** 🚨\n"
        f"{member.mention} has been deported from the US - ICE."
    )

    await ctx.send(message)
    await ctx.message.delete()
# ---------------- BIRTHDAY ----------------
@bot.event
async def on_member_update(before, after):
    before_roles = set(role.id for role in before.roles)
    after_roles = set(role.id for role in after.roles)
    if BIRTHDAY_ROLE_ID not in before_roles and BIRTHDAY_ROLE_ID in after_roles:
        channel = bot.get_channel(BIRTHDAY_CHANNEL_ID)
        if not channel: return
        embed = discord.Embed(
            title="🎉 Happy Birthday! 🎂",
            description=f"Everyone wish a very happy birthday to {after.mention}!",
            color=discord.Color.gold()
        )
        await channel.send(embed=embed)

# ---------------- EVENTS ----------------
if not os.path.exists(EVENTS_FILE):
    with open(EVENTS_FILE, "w") as f:
        json.dump([], f, indent=4)

def load_events():
    with open(EVENTS_FILE, "r") as f:
        return json.load(f)

def save_events(events):
    with open(EVENTS_FILE, "w") as f:
        json.dump(events, f, indent=4)

@bot.command()
async def createevent(ctx, name: str, description: str, time_str: str):
    try:
        est = pytz.timezone(TIME_ZONE)
        event_time = datetime.strptime(time_str, "%Y-%m-%d_%H:%M")
        event_time = est.localize(event_time)
    except ValueError:
        return await ctx.send("❌ Invalid format. Use YYYY-MM-DD_HH:MM")
    events = load_events()
    events.append({"name": name, "description": description, "time": event_time.isoformat(), "creator": str(ctx.author)})
    save_events(events)
    await ctx.send(f"✅ Event **{name}** created for {event_time.strftime('%B %d, %Y %H:%M EST')}")

@bot.command()
async def events(ctx):
    events = load_events()
    est = pytz.timezone(TIME_ZONE)
    now = datetime.now(est)
    upcoming_events = [e for e in events if datetime.fromisoformat(e["time"]) + timedelta(hours=1) >= now]
    save_events(upcoming_events)
    if not upcoming_events: return await ctx.send("ℹ️ No upcoming events.")
    embed = discord.Embed(title="📅 Upcoming Events", color=discord.Color.green())
    for e in upcoming_events:
        t = datetime.fromisoformat(e["time"]).strftime("%B %d, %Y %H:%M EST")
        embed.add_field(name=f"**{e['name']}**", value=f"{e['description']}\n🕒 {t}\n👤 Created by: {e['creator']}", inline=False)
    await ctx.send(embed=embed)
# ---------------- CHARECTER ----------------
# Replace with your actual admin role ID
MOD_ROLE_ID = 1320485868426891284

def is_admin(ctx):
    """Check if the user has the allowed admin/mod role"""
    return any(role.id == MOD_ROLE_ID for role in ctx.author.roles)

# ---------------- APPROVE COMMAND ----------------
@bot.command()
async def approved(ctx, member: discord.Member, *, character_name: str):
    """Approve a character for the mock government RP"""
    if not is_admin(ctx):
        return await ctx.send("❌ You do not have permission to approve characters.")

    try:
        # Delete the command message
        await ctx.message.delete()
    except discord.Forbidden:
        pass  # Can't delete messages

    # Create the embed
    embed = discord.Embed(
        title="✅ Character Approved!",
        description=f"{member.mention}'s character has been **approved** for the Simulated United States Government RP.",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )
    embed.add_field(name="Character Name", value=character_name, inline=False)
    embed.add_field(name="Approved By", value=ctx.author.mention, inline=False)
    embed.set_footer(text="Simulated United States Government", icon_url=ctx.author.display_avatar.url)

    await ctx.send(embed=embed)

# ---------------- DENY COMMAND ----------------
@bot.command()
async def denied(ctx, member: discord.Member, *, reason: str):
    """Deny a character for the mock government RP"""
    if not is_admin(ctx):
        return await ctx.send("❌ You do not have permission to deny characters.")

    try:
        # Delete the command message
        await ctx.message.delete()
    except discord.Forbidden:
        pass  # Can't delete messages

    # Create the embed
    embed = discord.Embed(
        title="❌ Character Denied",
        description=f"{member.mention}'s character has been **denied** for the Simulated United States Government RP.",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.add_field(name="Denied By", value=ctx.author.mention, inline=False)
    embed.set_footer(text="Simulated United States Government", icon_url=ctx.author.display_avatar.url)

    await ctx.send(embed=embed)
# ---------------- CHATUSA ----------------
TARGET_CHANNEL_ID = 1343653737176236124
PROFILE_FILE = "profiles.json"
# ---------------- HELPERS ----------------
def load_profiles():
    try:
        with open(PROFILE_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_profiles(data):
    with open(PROFILE_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------------- COMMANDS ----------------
@bot.command()
async def setprofile(ctx, *, profile_text: str):
    """
    Usage:
    !setprofile Joe Biden @thepresident
    """
    if "@" not in profile_text:
        await ctx.send(
            "❌ Include a username with @ (example: Joe Biden @thepresident)",
            delete_after=5
        )
        return

    split_index = profile_text.rfind("@")
    name = profile_text[:split_index].strip()
    username = profile_text[split_index + 1 :].strip()

    profiles = load_profiles()
    profiles[str(ctx.author.id)] = {
        "name": name,
        "username": username
    }
    save_profiles(profiles)

    await ctx.send(
        f"✅ Profile set as **{name} (@{username})**",
        delete_after=5
    )
    await ctx.message.delete()

# ---------------- MESSAGE → EMBED ----------------
@bot.event
async def on_message(message):
    await bot.process_commands(message)

    if message.author.bot:
        return

    if message.channel.id != TARGET_CHANNEL_ID:
        return

    profiles = load_profiles()
    user_profile = profiles.get(str(message.author.id), {})

    name = user_profile.get("name", message.author.display_name)
    username = user_profile.get("username", message.author.name)

    embed = discord.Embed(
        description=f"**Post:**\n{message.content or '\u200b'}",
        color=discord.Color.blue()
    )

    # SERVER profile picture (guild avatar if set, fallback handled by Discord)
    embed.set_author(
        name=f"{name} (@{username})",
        icon_url=message.author.display_avatar.url
    )

    # Attach first image if present
    if message.attachments:
        embed.set_image(url=message.attachments[0].url)

    embed.set_footer(
        text=f"ChatUSA • {datetime.utcnow().strftime('%B %d, %Y • %H:%M UTC')}"
    )

    await message.delete()
    sent_message = await message.channel.send(embed=embed)

    # Reactions
    await sent_message.add_reaction("💙")
    await sent_message.add_reaction("🔁")
# ---------------- ON READY ----------------
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    if not advance_time.is_running():
        advance_time.start()

# ---------------- RUN BOT ----------------
bot.run(TOKEN, log_handler=handler, log_level=logging.DEBUG)
