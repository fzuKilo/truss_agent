import os
import re

def fix_unicode_in_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        original = content
        # Replace all Unicode special characters
        replacements = {
            '✓': '[OK]',
            '✗': '[ERROR]',
            '●': '*',
            '○': 'o',
            '◆': '*',
            '◇': 'o',
            '■': '*',
            '□': 'o',
            '▪': '-',
            '▫': '-',
            '•': '-',
            '‣': '-',
            '⁃': '-',
            '→': '->',
            '←': '<-',
            '↓': '|',
            '↑': '^',
            '│': '|',
            '─': '-',
            '├': '+',
            '└': '+',
            '┼': '+',
            '┤': '+',
            '┴': '+',
            '┬': '+',
            '┌': '+',
            '┐': '+',
            '┘': '+',
            '═': '=',
            '║': '|',
            '╔': '+',
            '╗': '+',
            '╚': '+',
            '╝': '+',
            '╠': '+',
            '╣': '+',
            '╦': '+',
            '╩': '+',
            '╬': '+'
        }

        for old, new in replacements.items():
            content = content.replace(old, new)

        # Remove all emojis
        content = re.sub(r'[\U0001F300-\U0001F9FF]', '', content)

        if content != original:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
    except Exception as e:
        print(f'Error processing {filepath}: {e}')
    return False

# Fix all Python files
count = 0
for root, dirs, files in os.walk('.'):
    for file in files:
        if file.endswith('.py') and file != 'fix_unicode.py':
            filepath = os.path.join(root, file)
            if fix_unicode_in_file(filepath):
                print(f'Fixed: {filepath}')
                count += 1

print(f'\nTotal files fixed: {count}')
