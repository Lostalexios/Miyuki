
import discord
import os

from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv
from discord import app_commands

# =====================================
# CONFIGURATION
# =====================================

load_dotenv(Path(__file__).with_name(".env"))

TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise ValueError("DISCORD_TOKEN missing from .env")

print("Token loaded successfully!")

# =====================================
# BOT SETUP
# =====================================

class Miyuki(discord.Client):

    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        self.synced_servers = set()

    async def setup_hook(self):
        synced = await self.tree.sync()
        print(f"Global commands synced: {len(synced)}")

    async def sync_server(self, guild):
        try:
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)

            self.synced_servers.add(guild.id)

            print(f"\nServer: {guild.name}")
            print(f"Synced {len(synced)} commands")

            for command in synced:
                print(f"/{command.name}")

        except discord.HTTPException as error:
            print(f"Sync failed: {error}")


bot = Miyuki()

# =====================================
# STARTUP
# =====================================

@bot.event
async def on_ready():

    print(f"\n{bot.user} is online!")

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="over the server | /help"
        )
    )

    for guild in bot.guilds:
        if guild.id not in bot.synced_servers:
            await bot.sync_server(guild)


@bot.event
async def on_guild_join(guild):
    await bot.sync_server(guild)

# =====================================
# SECURITY AND ROLE PROTECTION
# =====================================

def can_moderate(interaction, member):

    guild = interaction.guild
    moderator = interaction.user

    if guild is None or guild.me is None:
        return False

    if not isinstance(moderator, discord.Member):
        return False

    if member.id == moderator.id:
        return False

    if member.id == bot.user.id:
        return False

    if member.id == guild.owner_id:
        return False

    if (
        moderator.id != guild.owner_id
        and moderator.top_role <= member.top_role
    ):
        return False

    if guild.me.top_role <= member.top_role:
        return False

    return True


async def deny(interaction):
    await interaction.response.send_message(
        "You cannot moderate this member.",
        ephemeral=True
    )

# =====================================
# HELLO COMMAND
# =====================================

@bot.tree.command(
    name="hello",
    description="Greet Miyuki"
)
async def hello(interaction: discord.Interaction):

    await interaction.response.send_message(
        f"Hello, {interaction.user.mention}! "
        "I'm Miyuki ❄️"
    )

# =====================================
# PING COMMAND
# =====================================

@bot.tree.command(
    name="ping",
    description="Check Miyuki's latency"
)
async def ping(interaction: discord.Interaction):

    latency = round(bot.latency * 1000)

    await interaction.response.send_message(
        f"🏓 Pong! `{latency}ms`"
    )

# =====================================
# KICK COMMAND
# =====================================

@bot.tree.command(
    name="kick",
    description="Kick a member from the server"
)
@app_commands.guild_only()
@app_commands.default_permissions(kick_members=True)
@app_commands.checks.has_permissions(kick_members=True)
@app_commands.checks.bot_has_permissions(kick_members=True)
async def kick(
    interaction: discord.Interaction,
    member: discord.Member,
    reason: str = "No reason provided"
):

    if not can_moderate(interaction, member):
        return await deny(interaction)

    await member.kick(
        reason=f"{interaction.user}: {reason}"[:512]
    )

    await interaction.response.send_message(
        f"👢 **{member} has been kicked.**\n"
        f"Reason: {reason}",
        allowed_mentions=discord.AllowedMentions.none()
    )

# =====================================
# BAN COMMAND
# =====================================

@bot.tree.command(
    name="ban",
    description="Ban a member from the server"
)
@app_commands.guild_only()
@app_commands.default_permissions(ban_members=True)
@app_commands.checks.has_permissions(ban_members=True)
@app_commands.checks.bot_has_permissions(ban_members=True)
async def ban(
    interaction: discord.Interaction,
    member: discord.Member,
    reason: str = "No reason provided"
):

    if not can_moderate(interaction, member):
        return await deny(interaction)

    await member.ban(
        reason=f"{interaction.user}: {reason}"[:512],
        delete_message_seconds=0
    )

    await interaction.response.send_message(
        f"🔨 **{member} has been banned.**\n"
        f"Reason: {reason}",
        allowed_mentions=discord.AllowedMentions.none()
    )

# =====================================
# TIMEOUT COMMAND
# =====================================

@bot.tree.command(
    name="timeout",
    description="Temporarily mute a member"
)
@app_commands.guild_only()
@app_commands.default_permissions(moderate_members=True)
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.checks.bot_has_permissions(moderate_members=True)
async def timeout(
    interaction: discord.Interaction,
    member: discord.Member,
    minutes: app_commands.Range[int, 1, 40320],
    reason: str = "No reason provided"
):

    if not can_moderate(interaction, member):
        return await deny(interaction)

    if member.guild_permissions.administrator or member.bot:
        return await deny(interaction)

    await member.timeout(
        timedelta(minutes=minutes),
        reason=f"{interaction.user}: {reason}"[:512]
    )

    await interaction.response.send_message(
        f"🔇 **{member} has been timed out.**\n"
        f"Duration: {minutes} minutes\n"
        f"Reason: {reason}",
        allowed_mentions=discord.AllowedMentions.none()
    )

# =====================================
# REMOVE TIMEOUT
# =====================================

@bot.tree.command(
    name="untimeout",
    description="Remove a member's timeout"
)
@app_commands.guild_only()
@app_commands.default_permissions(moderate_members=True)
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.checks.bot_has_permissions(moderate_members=True)
async def untimeout(
    interaction: discord.Interaction,
    member: discord.Member
):

    if not can_moderate(interaction, member):
        return await deny(interaction)

    await member.timeout(
        None,
        reason=f"Timeout removed by {interaction.user}"
    )

    await interaction.response.send_message(
        f"🔊 Timeout removed from **{member}**.",
        allowed_mentions=discord.AllowedMentions.none()
    )

# =====================================
# CLEAR MESSAGES
# =====================================

@bot.tree.command(
    name="clear",
    description="Delete recent messages"
)
@app_commands.guild_only()
@app_commands.default_permissions(manage_messages=True)
@app_commands.checks.has_permissions(manage_messages=True)
@app_commands.checks.bot_has_permissions(
    manage_messages=True,
    read_message_history=True
)
async def clear(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, 100]
):

    if not isinstance(
        interaction.channel,
        (discord.TextChannel, discord.Thread)
    ):
        return await interaction.response.send_message(
            "Use this command in a text channel.",
            ephemeral=True
        )

    await interaction.response.defer(ephemeral=True)

    deleted = await interaction.channel.purge(
        limit=amount
    )

    await interaction.followup.send(
        f"🧹 Successfully deleted {len(deleted)} messages.",
        ephemeral=True
    )

# =====================================
# HELP COMMAND
# =====================================

@bot.tree.command(
    name="help",
    description="Show all Miyuki commands"
)
async def help_command(
    interaction: discord.Interaction
):

    embed = discord.Embed(
        title="❄️ MIYUKI",
        description="Server Management & Moderation",
        color=0x89CFF0
    )

    embed.add_field(
        name="🌸 General Commands",
        value=(
            "`/hello` - Greet Miyuki\n"
            "`/ping` - Check latency\n"
            "`/help` - Show commands"
        ),
        inline=False
    )

    embed.add_field(
        name="🛡️ Moderation Commands",
        value=(
            "`/kick` - Kick a member\n"
            "`/ban` - Ban a member\n"
            "`/timeout` - Mute a member\n"
            "`/untimeout` - Remove timeout\n"
            "`/clear` - Delete messages"
        ),
        inline=False
    )

    embed.set_thumbnail(url=bot.user.display_avatar.url)

    embed.set_footer(
        text="Miyuki V2.1 | Server Guardian"
    )

    await interaction.response.send_message(embed=embed)

# =====================================
# ERROR HANDLING
# =====================================

@bot.tree.error
async def on_command_error(interaction, error):

    if isinstance(
        error, app_commands.MissingPermissions
    ):
        message = "❌ You don't have permission."

    elif isinstance(
        error, app_commands.BotMissingPermissions
    ):
        message = "❌ Miyuki is missing permissions."

    else:
        message = (
            "❌ Command failed. Check permissions "
            "and role hierarchy."
        )
        print(f"Command error: {error}")

    if interaction.response.is_done():
        await interaction.followup.send(
            message,
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            message,
            ephemeral=True
        )

# =====================================
# START MIYUKI
# =====================================

bot.run(TOKEN)
