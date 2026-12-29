import argparse
import asyncio
from setup_kashka import settings, ensure_model
import os
import re
import time
from collections import OrderedDict

import discord
import torch

from engine import load
from gpt_dialog import answer
from variety import frequent


def question(msg, bot_id):
    tag = rf"<@!?{bot_id}>"
    tagged = re.search(tag, msg.content)
    parent = getattr(msg.reference, "resolved", None)
    replying = getattr(getattr(parent, "author", None), "id", None) == bot_id
    name = re.match(r"^(однокая|kashka)\b[,:!\s]*", msg.content, re.I)
    if not (tagged or replying or name):
        return ""
    text = re.sub(tag, "", msg.content)
    text = re.sub(r"https?://\S+|<[@#][^>]+>", "", text)
    if name:
        text = text[name.end():]
    return " ".join(text.split())[:400] or ("мяу" if tagged or name else "")


class Kashka(discord.Client):
    def __init__(self, channels, model):
        intents = discord.Intents.none()
        intents.guilds = intents.guild_messages = intents.message_content = True
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none())
        self.channels_allowed = channels
        self.model_pair = model
        self.turns = OrderedDict()
        self.lock = asyncio.Lock()
        self.waiting = 0

    async def on_ready(self):
        print("Кашка в Discord. Разрешено каналов —", len(self.channels_allowed))

    async def on_message(self, msg):
        if (msg.channel.id not in self.channels_allowed or not msg.guild
                or msg.author.bot or msg.webhook_id or self.waiting >= 4
                or msg.type not in (discord.MessageType.default, discord.MessageType.reply)):
            return
        text = question(msg, self.user.id)
        if not text:
            return
        self.waiting += 1
        try:
            async with self.lock:
                key = (msg.channel.id, msg.author.id)
                now = time.monotonic()
                while self.turns and next(iter(self.turns.values()))[0] < now - 900:
                    self.turns.popitem(last=False)
                if text.casefold() == "/reset":
                    self.turns.pop(key, None)
                    await msg.reply("забыла", mention_author=False)
                    return
                _, history = self.turns.get(key, (0, []))
                # Compare only the bot's own replies already in this channel's RAM history.
                previous = [a for (cid, _), (_, turns) in reversed(self.turns.items())
                            if cid == msg.channel.id for _, a in reversed(turns)]
                avoid = previous[:40] + frequent(previous)
                async with msg.channel.typing():
                    reply = await asyncio.to_thread(answer, *self.model_pair, history, text, avoid=avoid)
                await msg.reply(reply[:500], mention_author=False, suppress_embeds=True)
                self.turns[key] = (time.monotonic(), (history + [(text, reply)])[-8:])
                self.turns.move_to_end(key)
                if len(self.turns) > 256:
                    self.turns.popitem(last=False)
        except discord.Forbidden:
            print("Нет прав на ответ в канале.")
        except discord.HTTPException as error:
            print("Ошибка Discord", error.status)
        finally:
            self.waiting -= 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="проверка без Discord")
    args = parser.parse_args()
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    try:
        if not args.test:
            token, channels = settings()
        ensure_model()
    except UnicodeError:
        raise SystemExit("Сохрани config.txt в кодировке UTF-8.") from None
    except OSError as exc:
        raise SystemExit(f"Ошибка установки ({type(exc).__name__}). Проверь интернет, свободное место и права на папку. См. README.md.") from None
    if args.test:
        print("Кашка —", answer(*load(), [], "привет, как дела?"))
        return
    print("Загружаю Кашку…")
    try:
        Kashka(channels, load()).run(token)
    except discord.LoginFailure:
        raise SystemExit("Проверь Bot Token.") from None
    except discord.PrivilegedIntentsRequired:
        raise SystemExit("Включи Message Content Intent в настройках бота.") from None


if __name__ == "__main__":
    main()

