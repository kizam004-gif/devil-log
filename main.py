import discord
from discord.ext import tasks, commands
from openai import OpenAI
import datetime
import pytz
import os
import asyncio

# Configurações via Variáveis de Ambiente (Mais seguro)
TOKEN = os.getenv("DISCORD_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "1501319865376440351"))
TARGET_TIME = os.getenv("TARGET_TIME", "03:00")

# Inicialização da OpenAI
client = OpenAI(api_key=OPENAI_API_KEY)

# Memória do Bot
user_memory = {}

# Configuração do Bot
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@tasks.loop(seconds=30)
async def check_time():
    br_tz = pytz.timezone('America/Sao_Paulo')
    now = datetime.datetime.now(br_tz)
    current_time = now.strftime("%H:%M")
    
    if current_time == TARGET_TIME:
        channel = bot.get_channel(CHANNEL_ID)
        if channel:
            try:
                await channel.send("mensagem de clima")
                print(f"Mensagem de clima enviada às {current_time}")
                await asyncio.sleep(61) # Evita repetição
            except Exception as e:
                print(f"Erro ao enviar: {e}")

@bot.event
async def on_ready():
    print(f"Bot Unificado online como {bot.user.name}")
    if not check_time.is_running():
        check_time.start()

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    # Responde apenas se for mencionado ou em DM
    if bot.user.mentioned_in(message) or isinstance(message.channel, discord.DMChannel):
        user_id = message.author.id
        if user_id not in user_memory:
            user_memory[user_id] = []
        
        # Limpa a menção do texto
        clean_content = message.content.replace(f'<@{bot.user.id}>', '').strip()
        
        # Adiciona à memória
        user_memory[user_id].append({"role": "user", "content": clean_content})
        if len(user_memory[user_id]) > 20:
            user_memory[user_id] = user_memory[user_id][-20:]
            
        async with message.channel.typing():
            try:
                completion = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": f"Você é um assistente inteligente no Discord. O nome do usuário é {message.author.display_name}. Responda sempre em Português (Brasil)."}
                    ] + user_memory[user_id]
                )
                reply = completion.choices[0].message.content
                user_memory[user_id].append({"role": "assistant", "content": reply})
                await message.reply(reply)
            except Exception as e:
                print(f"Erro na IA: {e}")
                await message.reply("Desculpe, tive um probleminha técnico agora. 😅")

    await bot.process_commands(message)

if __name__ == "__main__":
    if not TOKEN:
        print("ERRO: DISCORD_TOKEN não configurado!")
    else:
        bot.run(TOKEN)
