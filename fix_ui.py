"""
Quick script to remove ALL emojis from app.py
"""
import re

# Read the file
with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove ALL emojis using regex
emoji_pattern = re.compile("["
    u"\U0001F600-\U0001F64F"  # emoticons
    u"\U0001F300-\U0001F5FF"  # symbols & pictographs
    u"\U0001F680-\U0001F6FF"  # transport & map symbols
    u"\U0001F1E0-\U0001F1FF"  # flags
    u"\U00002702-\U000027B0"
    u"\U000024C2-\U0001F251"
    "]+", flags=re.UNICODE)

content = emoji_pattern.sub('', content)

# Also remove specific emoji strings we see in the code
content = content.replace('🏠 ', '')
content = content.replace('💻 ', '')
content = content.replace('🐙 ', '')
content = content.replace('📊 ', '')
content = content.replace('📦 ', '')
content = content.replace('🔒 ', '')
content = content.replace('📚 ', '')
content = content.replace('🔍 ', '')
content = content.replace('📁 ', '')
content = content.replace('🎯 ', '')
content = content.replace('🔐 ', '')
content = content.replace('🚀 ', '')
content = content.replace('📋 ', '')
content = content.replace('📊 ', '')
content = content.replace('📈 ', '')
content = content.replace('💾 ', '')
content = content.replace('🛠️ ', '')
content = content.replace('⚖️ ', '')
content = content.replace('⚠️ ', '')
content = content.replace('💡 ', '')
content = content.replace('🚨 ', '')
content = content.replace('🔧 ', '')
content = content.replace('📄 ', '')
content = content.replace('🔥 ', '')
content = content.replace('✨ ', '')
content = content.replace('⏸️ ', '')
content = content.replace('▶️ ', '')
content = content.replace('🛑 ', '')
content = content.replace('📂 ', '')
content = content.replace('📤 ', '')

# Write back
with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Removed all emojis from app.py")
