import re


def apply_rules(text, rules):
    for pattern, replacement in rules:
        if isinstance(pattern, str) and pattern.startswith('__builtin__'):
            builtin = pattern.split(':', 2)[1]
            if builtin == 'camel':
                parts = re.split(r'[\s_\-]+', text)
                text = parts[0].lower() + ''.join(p.capitalize() for p in parts[1:] if p)
            elif builtin == 'snake':
                text = re.sub(r'([a-z])([A-Z])', r'\1_\2', text)
                text = re.sub(r'[\s\-]+', '_', text)
                text = text.lower()
            elif builtin == 'kebab':
                text = re.sub(r'([a-z])([A-Z])', r'\1-\2', text)
                text = re.sub(r'[\s_]+', '-', text)
                text = text.lower()
            elif builtin == 'lower':
                text = text.lower()
            elif builtin == 'upper':
                text = text.upper()
            elif builtin == 'nospaces':
                text = text.replace(' ', '')
            elif builtin == 'strip':
                text = text.strip()
        else:
            text = re.sub(pattern, replacement, text)
    return text


def get_new_ext(rules):
    for pattern, _ in rules:
        if isinstance(pattern, str) and pattern.startswith('__builtin__:ext:'):
            return pattern.split(':', 3)[2]
    return None
