import discord
import os
from discord.ext import commands
from io import BytesIO
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright

# =========================
# CONFIG — EDIT ONLY THIS
# =========================

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

CHANNEL_IDS = [
    1457867053083132046,  # first server
]

PAGES = [
    ("Kilima Valley", "https://palia.th.gl/rummage-pile?map=kilima-valley"),
    ("Bahari Bay", "https://palia.th.gl/rummage-pile?map=bahari-bay"),
    ("Elderwood", "https://palia.th.gl/rummage-pile?map=elderwood"),
]

# =========================
# DISCORD SETUP
# =========================

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# =========================
# HELPERS
# =========================

async def screenshot_map(url: str) -> bytes:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1200, "height": 750})

        await page.goto(url, wait_until="networkidle", timeout=60000)

        try:
            await page.wait_for_selector("canvas", timeout=30000)
            canvas = page.locator("canvas").first
            img_bytes = await canvas.screenshot(type="png")
        except Exception:
            img_bytes = await page.screenshot(type="png", full_page=False)

        await browser.close()
        return img_bytes


def build_header_embed():
    pt = ZoneInfo("America/Los_Angeles")
    tomorrow = datetime.now(pt) + timedelta(days=1)
    date_str = tomorrow.strftime("%d %B %Y")

    elderwood = "https://palia.th.gl/rummage-pile?map=elderwood"
    kilima = "https://palia.th.gl/rummage-pile?map=kilima-valley"
    bahari = "https://palia.th.gl/rummage-pile?map=bahari-bay"

    embed = discord.Embed(
        title="Rummage Pile – Daily",
        description=f"Elderwood, Kilima, & Bahari — **{date_str}**\nRummage Pile Locations"
    )

    embed.add_field(
        name="🗺️ Interactive maps (recommended):",
        value=(
            f"[Elderwood]({elderwood}) • "
            f"[Kilima]({kilima}) • "
            f"[Bahari]({bahari}) • "
        ),
        inline=False
    )

    embed.add_field(
        name="💙 Support the map creator:",
        value=(
            "These maps are powered by the amazing work at palia.th.gl. "
            "For live tracking, overlays, and real-time updates, check out the "
            "[TH.GL Companion App](https://palia.th.gl)."
        ),
        inline=False
    )

    return embed


async def post_to_channel(channel_id: int):
    channel = bot.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except Exception as e:
            print(f"[WARN] Could not fetch channel {channel_id}: {e}")
            return

    screenshots = []
    for name, url in PAGES:
        img = await screenshot_map(url)
        filename = f"{name.replace(' ', '_')}.png"
        screenshots.append((name, filename, img))

    embeds = [build_header_embed()]
    for name, filename, _img in screenshots:
        e = discord.Embed(title=name)
        e.set_image(url=f"attachment://{filename}")
        embeds.append(e)

    files = [
        discord.File(BytesIO(img), filename=filename)
        for (_name, filename, img) in screenshots
    ]

    try:
        await channel.send(embeds=embeds, files=files)
        print(f"[OK] Posted to channel {channel_id}")
    except Exception as e:
        print(f"[ERROR] Failed posting to channel {channel_id}: {e}")


async def post_daily_images():
    for cid in CHANNEL_IDS:
        await post_to_channel(cid)

# =========================
# RUN ON START
# =========================

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} — posting now...")
    try:
        await post_daily_images()
        print("Done posting — exiting.")
    finally:
        await bot.close()

bot.run(TOKEN)