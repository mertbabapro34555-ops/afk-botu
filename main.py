import os
import asyncio
import discord
from discord import app_commands
from discord.ext import commands, tasks

# ============================================
#  AYARLAR - Railway > Variables kısmına ekle:
#  DISCORD_BOT_TOKEN -> botun tokenı
#  GUILD_ID           -> sunucunun ID'si
#  VOICE_CHANNEL_ID   -> botun 7/24 kalacağı ses kanalının ID'si
# ============================================

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID", "0"))
VOICE_CHANNEL_ID = int(os.getenv("VOICE_CHANNEL_ID", "0"))

intents = discord.Intents.default()
intents.voice_states = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)


async def connect_to_voice(channel: discord.VoiceChannel):
    guild = channel.guild
    vc = guild.voice_client

    if vc and vc.is_connected():
        if vc.channel.id != channel.id:
            await vc.move_to(channel)
        return vc

    return await channel.connect(reconnect=True, self_deaf=True)


@bot.event
async def on_ready():
    print(f"Giriş yapıldı: {bot.user}")

    try:
        synced = await bot.tree.sync()
        print(f"Slash komutları senkronize edildi: {len(synced)} komut aktif.")
    except Exception as e:
        print(f"Slash komut senkronizasyon hatası: {e}")

    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        print("GUILD_ID hatalı ya da bot bu sunucuda değil.")
        return

    channel = guild.get_channel(VOICE_CHANNEL_ID)
    if channel is None or not isinstance(channel, discord.VoiceChannel):
        print("VOICE_CHANNEL_ID hatalı ya da bu bir ses kanalı değil.")
        return

    try:
        await connect_to_voice(channel)
        print(f"Ses kanalına bağlandı: {channel.name}")
    except Exception as e:
        print(f"Bağlanma hatası: {e}")

    if not keep_alive_loop.is_running():
        keep_alive_loop.start()


@bot.event
async def on_voice_state_update(member, before, after):
    """Bot bir şekilde kanaldan atılırsa/düşerse otomatik geri bağlanır."""
    if member.id != bot.user.id:
        return
    if after.channel is None:
        guild = bot.get_guild(GUILD_ID)
        if guild is None:
            return
        channel = guild.get_channel(VOICE_CHANNEL_ID)
        if channel:
            await asyncio.sleep(2)
            try:
                await connect_to_voice(channel)
            except Exception as e:
                print(f"Yeniden bağlanma hatası: {e}")


@tasks.loop(minutes=1)
async def keep_alive_loop():
    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        return
    channel = guild.get_channel(VOICE_CHANNEL_ID)
    if channel is None:
        return

    vc = guild.voice_client
    if vc is None or not vc.is_connected():
        try:
            await connect_to_voice(channel)
            print("Ses kanalına yeniden bağlanıldı.")
        except Exception as e:
            print(f"Bağlanma hatası: {e}")


# ============================================
#  SLASH KOMUTLARI ( / ile kullanılır )
# ============================================

@bot.tree.command(name="sese_gel", description="Botu ayarlı ses kanalına sokar")
async def sese_gel(interaction: discord.Interaction):
    await interaction.response.defer()  # 3 saniye limitini aşmamak için önce "bekle" sinyali gönder
    guild = interaction.guild
    channel = guild.get_channel(VOICE_CHANNEL_ID)
    if channel is None:
        await interaction.followup.send("VOICE_CHANNEL_ID ayarlı değil ya da hatalı.", ephemeral=True)
        return
    try:
        await connect_to_voice(channel)
        await interaction.followup.send(f"Bağlandım: {channel.name}")
    except Exception as e:
        await interaction.followup.send(f"Bağlanma hatası: {e}", ephemeral=True)


@bot.tree.command(name="cik", description="Botu ses kanalından çıkarır")
async def cik(interaction: discord.Interaction):
    await interaction.response.defer()
    keep_alive_loop.stop()
    vc = interaction.guild.voice_client
    if vc:
        await vc.disconnect()
    await interaction.followup.send("Ses kanalından çıktım.")


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_BOT_TOKEN ortam değişkeni bulunamadı!")
    bot.run(TOKEN)
