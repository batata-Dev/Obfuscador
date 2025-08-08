import os
import discord
from discord.ext import commands
from discord.ui import Button, View
import random
import string
import ast
import re
import io
import base64
import zlib
from typing import Optional

# ========= CONFIGURAÇÕES ========= #
TOKEN = os.environ.get("TOKEN")  # Variável de ambiente na Railway
SERVER_WARNING = "⚠️ **Este bot só funciona em mensagens privadas (DMs)!**\nPor favor, me envie uma mensagem direta para usar este serviço."

# ========= FUNÇÕES DE OFUSCAÇÃO ========= #
def generate_random_name():
    """Gera um nome aleatório para variáveis/funções"""
    return '_' + ''.join(random.choices(string.ascii_letters + string.digits, k=10))

def obfuscate_string(s: str) -> str:
    """Ofusca strings usando codificação base64 + compressão"""
    encoded = base64.b64encode(zlib.compress(s.encode('utf-8'))).decode('utf-8')
    return f'zlib.decompress(base64.b64decode("{encoded}")).decode("utf-8")'

def advanced_obfuscate(code: str) -> str:
    """Ofuscação avançada do código Python"""
    try:
        # Parse do código AST
        tree = ast.parse(code)
        
        # Mapeamento para renomear variáveis/funções
        name_map = {}
        
        # Identificar todos os nomes no código
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
                if node.id not in name_map and not node.id.startswith('__'):
                    name_map[node.id] = generate_random_name()
        
        # Substituir nomes no código
        for old_name, new_name in name_map.items():
            code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
        
        # Ofuscar strings literais
        strings = re.findall(r'([\'"])(.*?)\1', code)
        for quote, s in set(strings):
            if s and len(s) < 1000:  # Não ofuscar strings muito grandes
                code = code.replace(f'{quote}{s}{quote}', obfuscate_string(s))
        
        return code
    
    except Exception as e:
        raise Exception(f"Erro durante ofuscação: {str(e)}")

# ========= LÓGICA DO BOT ========= #
class ConfirmView(View):
    def __init__(self, attachment: discord.Attachment):
        super().__init__(timeout=120)
        self.attachment = attachment
    
    @discord.ui.button(label="✅ Aceitar", style=discord.ButtonStyle.green)
    async def accept(self, interaction: discord.Interaction, button: Button):
        await interaction.response.defer()
        
        try:
            # Baixar e decodificar o arquivo
            file_content = await self.attachment.read()
            code = file_content.decode('utf-8')
            
            # Ofuscar o código
            obfuscated_code = advanced_obfuscate(code)
            
            # Preparar arquivo para envio
            file = discord.File(
                fp=io.BytesIO(obfuscated_code.encode()),
                filename=f"obfuscated_{self.attachment.filename}"
            )
            
            # Enviar resultado
            embed = discord.Embed(
                title="✅ Arquivo Obfuscado com Sucesso",
                description=f"`{self.attachment.filename}` foi ofuscado.",
                color=discord.Color.green()
            )
            await interaction.followup.send(embed=embed, file=file)
        
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ Erro na Ofuscação",
                description=f"```{str(e)}```",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=error_embed)
        
        self.stop()
    
    @discord.ui.button(label="❌ Cancelar", style=discord.ButtonStyle.red)
    async def decline(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_message("Operação cancelada pelo usuário.")
        self.stop()

# ========= INICIALIZAÇÃO DO BOT ========= #
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user.name}")
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.listening,
        name="seus arquivos .py"
    ))

@bot.event
async def on_message(message: discord.Message):
    if message.author == bot.user:
        return
    
    # Responder apenas em DMs
    if not isinstance(message.channel, discord.DMChannel):
        if message.content.startswith("!"):
            await message.reply(SERVER_WARNING)
        return
    
    # Verificar anexos .py
    for attachment in message.attachments:
        if attachment.filename.endswith('.py'):
            embed = discord.Embed(
                title="🔐 Python Obfuscator",
                description=f"Você deseja ofuscar `{attachment.filename}`?",
                color=discord.Color.blue()
            )
            embed.add_field(
                name="Aviso",
                value="O código será modificado para dificultar a leitura/reversão.",
                inline=False
            )
            
            await message.reply(embed=embed, view=ConfirmView(attachment))
            break

# ========= INICIAR BOT ========= #
if __name__ == "__main__":
    if not TOKEN:
        raise ValueError("Token do Discord não encontrado nas variáveis de ambiente!")
    bot.run(TOKEN)