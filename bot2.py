import os
import discord
from discord.ext import commands
import asyncio
import random

# ===== CONFIG (CITESTE DIN VARIABILELE RAILWAY) =====
TOKEN = os.getenv("DISCORD_TOKEN")
MASTER_USER_ID = int(os.getenv("MASTER_USER_ID", 0))
CONTROL_CHANNEL_ID = int(os.getenv("CONTROL_CHANNEL_ID", 0))

if not TOKEN:
    print("❌ ERROR: DISCORD_TOKEN not set in environment variables!")
    exit(1)

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

def is_master(ctx):
    return ctx.author.id == MASTER_USER_ID

# ===== DEBUG COMMANDS =====

@bot.command(name="testdm")
async def test_dm(ctx, user_id: int, *, message: str):
    """Test DM to a specific user."""
    if not is_master(ctx): return
    try:
        user = await bot.fetch_user(user_id)
        await user.send(message)
        await ctx.send(f"✅ DM sent to {user.name} ({user.id})")
    except Exception as e:
        await ctx.send(f"❌ Error: {e}")

@bot.command(name="membercount")
async def member_count(ctx, guild_id: int):
    """Show member count of a server."""
    if not is_master(ctx): return
    guild = bot.get_guild(guild_id)
    if not guild:
        await ctx.send("❌ Server not found.")
        return
    await ctx.send(f"👥 **{guild.name}** has {len(guild.members)} members.")

@bot.command(name="servers")
async def list_servers(ctx):
    """List all servers the bot is in."""
    if not is_master(ctx): return
    msg = "🌍 **Servers:**\n"
    for g in bot.guilds:
        msg += f"`{g.id}` - {g.name} ({len(g.members)} members)\n"
    await ctx.send(msg)

# ===== SAFE MASS DM (WITH LONG DELAYS) =====

@bot.command(name="dmall")
async def dm_all(ctx, guild_id: int, channel_id: int):
    """Send DM to ALL members with redeem button - SAFE MODE with long delays."""
    if not is_master(ctx): return
    
    await ctx.send("⚠️ **WARNING:** This will send DMs to all members. It will take a long time (5-10 seconds per DM). Do not spam this command.")
    
    guild = bot.get_guild(guild_id)
    if not guild:
        await ctx.send("❌ Server not found.")
        return
    
    channel = bot.get_channel(channel_id)
    if not channel:
        await ctx.send("❌ Channel not found.")
        return
    
    channel_link = f"https://discord.com/channels/{guild.id}/{channel.id}"
    
    real_members = [m for m in guild.members if not m.bot]
    await ctx.send(f"📨 Sending DMs to {len(real_members)} real members in **{guild.name}**...")
    await ctx.send(f"⏱️ Estimated time: ~{len(real_members) * 6 // 60} minutes")
    
    success = 0
    failed = 0
    skipped_bots = len(guild.members) - len(real_members)
    rate_limited = 0
    
    for idx, member in enumerate(real_members):
        try:
            embed = discord.Embed(
                title="🎉 CONGRATULATIONS! 🎉",
                description=(
                    "**GEN WOWWWW!**\n\n"
                    f"You have won a **FREE Brawl Pass Plus**!\n\n"
                    f"📌 **Redeem it now in:** <#{channel.id}>\n\n"
                    "Click the button below to go to the redeem channel!"
                ),
                color=discord.Color.gold()
            )
            embed.set_footer(text="Brawl Pass Plus | Limited Offer")
            
            view = discord.ui.View()
            view.add_item(discord.ui.Button(
                label="🎮 Redeem Now",
                style=discord.ButtonStyle.primary,
                url=channel_link
            ))
            
            await member.send(embed=embed, view=view)
            success += 1
            
            delay = random.uniform(5.0, 8.0)
            await asyncio.sleep(delay)
            
        except discord.Forbidden:
            failed += 1
            await asyncio.sleep(1.0)
        except discord.HTTPException as e:
            if e.status == 429:
                rate_limited += 1
                retry_after = e.retry_after if hasattr(e, 'retry_after') else 30
                await ctx.send(f"⚠️ Rate limit! Pausing {retry_after} sec...")
                await asyncio.sleep(retry_after + 2)
            else:
                failed += 1
                await asyncio.sleep(1.0)
        except Exception:
            failed += 1
            await asyncio.sleep(1.0)
        
        if (idx + 1) % 50 == 0:
            await ctx.send(
                f"📊 Progress: {success} sent, {failed} failed, {skipped_bots} bots skipped. "
                f"({idx + 1}/{len(real_members)})"
            )
    
    await ctx.send(
        f"✅ **DMs completed!**\n"
        f"📨 Sent: {success}\n"
        f"❌ Failed: {failed}\n"
        f"🤖 Bots skipped: {skipped_bots}\n"
        f"⚠️ Rate limit hits: {rate_limited}\n"
        f"⏱️ Total members processed: {len(real_members)}"
    )

# ===== REDEEM STORAGE =====

redeemed_users = set()

class BrawlRedeemButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="🎮 Redeem Brawl Pass Plus",
            style=discord.ButtonStyle.primary,
            custom_id="brawl_redeem"
        )
    
    async def callback(self, interaction: discord.Interaction):
        user = interaction.user
        guild = interaction.guild
        
        if user.id in redeemed_users:
            await interaction.response.send_message(
                f"❌ {user.mention}, you already redeemed!",
                ephemeral=True
            )
            return
        
        try:
            invites = await guild.invites()
            user_invites = 0
            for invite in invites:
                if invite.inviter and invite.inviter.id == user.id:
                    user_invites += invite.uses if invite.uses else 0
        except:
            user_invites = 0
        
        if user_invites < 8:
            await interaction.response.send_message(
                f"❌ {user.mention}, you need **8 invites**. You have only **{user_invites}**.",
                ephemeral=True
            )
            return
        
        redeemed_users.add(user.id)
        
        await interaction.response.send_message(
            f"✅ **{user.mention}**, you have been claimed successfully!",
            ephemeral=True
        )
        
        owner = bot.get_user(MASTER_USER_ID)
        if owner:
            try:
                embed = discord.Embed(
                    title="🎮 NEW BRAWL PASS PLUS REDEEM",
                    description=(
                        f"**User:** {user.mention} (`{user.id}`)\n"
                        f"**Server:** {guild.name} (`{guild.id}`)\n"
                        f"**Invites:** {user_invites}\n"
                        f"**Status:** Successfully redeemed!"
                    ),
                    color=discord.Color.green()
                )
                await owner.send(embed=embed)
            except:
                pass
        
        control_channel = bot.get_channel(CONTROL_CHANNEL_ID)
        if control_channel:
            try:
                await control_channel.send(
                    f"🎮 **{user}** just redeemed Brawl Pass Plus in **{guild.name}**! (Invites: {user_invites})"
                )
            except:
                pass

class BrawlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(BrawlRedeemButton())

@bot.command(name="brawl")
async def send_brawl_button(ctx, channel_id: int):
    """Send redeem button to a channel."""
    if not is_master(ctx): return
    channel = bot.get_channel(channel_id)
    if not channel:
        await ctx.send("❌ Channel not found.")
        return
    
    embed = discord.Embed(
        title="🎮 Brawl Pass Plus - Redeem",
        description=(
            "Click the button below to redeem.\n\n"
            "**Requirement:** 8 invites on this server.\n"
            "**Limit:** One redeem per person."
        ),
        color=discord.Color.gold()
    )
    view = BrawlView()
    await channel.send(embed=embed, view=view)
    await ctx.send(f"✅ Button sent to {channel.mention}.")

# ===== EVENT =====

@bot.event
async def on_ready():
    print(f"✅ Bot online as {bot.user}")
    print("⚠️ Commands: !brawl, !dmall, !testdm, !membercount, !servers")
    print("⚠️ Use !dmall with caution - long delays to avoid rate limits")

# ===== RUN =====

if __name__ == "__main__":
    bot.run(TOKEN)