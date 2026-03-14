import os

import discord
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents,
    help_command=None,
)

# --- helper: ticket channel setup ---
async def _get_or_create_ticket_category(guild: discord.Guild) -> discord.CategoryChannel | None:
    # Change this name if you want a different category for tickets.
    name = "˚₊٠ ୨ 𝗧𝗜𝗖𝗞𝗘𝗧 𝗪𝗜𝗡𝗗𝗢𝗪𝗦 ୧ ٠₊˚"
    cat = discord.utils.get(guild.categories, name=name)
    if cat:
        return cat

    try:
        return await guild.create_category(name)
    except discord.Forbidden:
        return None


class WindowTicketView(discord.ui.View):
    """A View with a select menu that creates a ticket immediately when selected."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.select(
        placeholder="เลือก Windows ที่สนใจ...",
        min_values=1,
        max_values=1,
        options=[
            discord.SelectOption(label="Windows 10", description="ราคา 119 บาท", value="Windows 10"),
            discord.SelectOption(label="Windows 11", description="ราคา 119 บาท", value="Windows 11"),
            discord.SelectOption(label="Kernel", description="ราคา 169 บาท", value="Kernel"),
            discord.SelectOption(label="Ghost", description="ราคา 169 บาท", value="Ghost"),
            discord.SelectOption(label="Atlas OS", description="ราคา 129 บาท", value="Atlas OS"),
            discord.SelectOption(label="Setting RP", description="ราคา 249 บาท", value="Setting RP"),
            discord.SelectOption(label="สอบถาม Windows อื่นๆ", description="สอบถามเพิ่มเติม", value="สอบถาม Windows อื่นๆ"),
        ],
    )
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        selected = select.values[0]

        guild = interaction.guild
        if not guild:
            await interaction.response.send_message(
                "❌ คำสั่งนี้ต้องใช้ในเซิร์ฟเวอร์ (ไม่สามารถใช้ใน DM ได้)",
                ephemeral=True,
            )
            return

        cat = await _get_or_create_ticket_category(guild)
        if not cat:
            await interaction.response.send_message(
                "❌ บอทไม่มีสิทธิ์สร้าง Category/Channel กรุณาไปตั้งสิทธิ์ให้บอทก่อน",
                ephemeral=True,
            )
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }

        chan_name = f"ticket-{interaction.user.name}".lower().replace(" ", "-")

        channel = await guild.create_text_channel(
            name=chan_name,
            category=cat,
            overwrites=overwrites,
            topic=f"Ticket created by {interaction.user} (เลือก: {selected})",
        )

        class _TicketCloseView(discord.ui.View):
            def __init__(self, owner_id: int):
                super().__init__(timeout=None)
                self.owner_id = owner_id

            @discord.ui.button(label="ปิด Ticket", style=discord.ButtonStyle.red, emoji="🔒")
            async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
                if interaction.user.id != self.owner_id and not interaction.user.guild_permissions.manage_channels:
                    await interaction.response.send_message(
                        "❌ คุณไม่มีสิทธิ์ปิด ticket นี้", ephemeral=True
                    )
                    return

                await interaction.response.send_message(
                    "✅ ปิด ticket แล้ว (ช่องจะถูกลบ)", ephemeral=True
                )

                # Delete this channel (ticket closed)
                try:
                    await channel.delete(reason=f"Ticket closed by {interaction.user}")
                except discord.HTTPException:
                    # ถ้าลบไม่ได้ ก็แค่ปิดปุ่มแทน
                    button.disabled = True
                    await interaction.message.edit(view=self)

        await channel.send(
            f"สวัสดี {interaction.user.mention}!\n"
            f"คุณเลือก: **{selected}**\n"
            "ทางทีมงานจะติดต่อกลับในช่องนี้เร็วๆ นี้ 🙂",
            view=_TicketCloseView(interaction.user.id),
        )

        await interaction.response.send_message(
            f"✅ สร้าง ticket แล้ว: {channel.mention}",
            ephemeral=True,
        )


@bot.command(name="shop")
async def shop_command(ctx: commands.Context):
    embed = discord.Embed(
        title="🛒 Reshot Store Windows & Rent ร้านเปิดแล้วนะครับ",
        description=(
            "💻 **สนใจ Windows ตัวไหนดีครับ**\n"
            "🔹 มีทั้ง 10 และ 11 ราคา 119 บาท\n"
            "🔹 Kernel ราคา 169 บาท\n"
            "🔹 Ghost ราคา 169 บาท\n"
            "🔹 Atlas Os ราคา 129 บาท\n"
            "🔹 และอื่นๆ สามารถสอบถามเพิ่มเติมได้ครับ\n"
            "⚙️ **มี Setting RP จำหน่ายด้วยน้า ราคา 249 บาทคร้าบ**\n"
            
        ),
        color=0x00FFCC,
    )

    embed.set_image(
        url="https://i.pinimg.com/originals/96/c7/b0/96c7b05e64248b96016579e65b978f8d.gif"
    )

    view = WindowTicketView()
    await ctx.send(embed=embed, view=view)


@bot.event
async def on_ready():
    print(f"Bot logged in as {bot.user} (ID: {bot.user.id})")
    bot.loop.create_task(_start_keep_alive_server())


TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "Missing DISCORD_TOKEN environment variable.\n"
        "Set DISCORD_TOKEN in your host (Replit Secrets / environment variables) and restart."
    )


async def _start_keep_alive_server():
    """Start a minimal webserver so external pings can keep the process awake."""

    try:
        from aiohttp import web
    except ImportError:  # pragma: no cover
        print("Warning: aiohttp is not installed, keep-alive server will not run.")
        return

    async def _handle(_request):
        return web.Response(text="OK")

    app = web.Application()
    app.add_routes([web.get("/", _handle)])

    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 8000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"Keep-alive server running on port {port} (ping to stay awake)")


bot.run(TOKEN)
