"""Resolve the live session's keyboard layout into a console keymap."""
import os
import re

KBD_MODEL_MAP = '/usr/share/systemd/kbd-model-map'
KEYMAPS_DIR = '/usr/share/keymaps'
SAFE_NAME = re.compile(r'^[A-Za-z0-9_+-]+$')


def _parse_xkb_spec(spec):
    if not isinstance(spec, str):
        return '', ''
    layout, _, variant = spec.strip().partition('+')
    layout = layout if SAFE_NAME.match(layout) else ''
    variant = variant if (variant and SAFE_NAME.match(variant)) else ''
    return layout, variant


def active_xkb_source(sources, mru_sources=()):
    """Return (layout, variant) of the active XKB input source, or ('', '')."""
    for seq in (mru_sources, sources):
        for entry in seq or ():
            if not isinstance(entry, (tuple, list)) or len(entry) != 2:
                continue
            kind, spec = entry
            if kind != 'xkb':
                continue
            layout, variant = _parse_xkb_spec(spec)
            if layout:
                return layout, variant
    return '', ''


def _has_console_keymap(name, keymaps_dir=KEYMAPS_DIR):
    if not name or not SAFE_NAME.match(name) or not os.path.isdir(keymaps_dir):
        return False
    targets = (f'{name}.map.gz', f'{name}.map')
    for _, _, files in os.walk(keymaps_dir):
        for target in targets:
            if target in files:
                return True
    return False


def xkb_to_vconsole(layout, variant='', kbd_model_map=KBD_MODEL_MAP,
                    keymaps_dir=KEYMAPS_DIR):
    """Map an XKB (layout, variant) pair to a Linux console keymap name."""
    layout, _ = _parse_xkb_spec(layout)
    variant = variant.strip() if (isinstance(variant, str) and SAFE_NAME.match(variant.strip())) else ''
    if not layout:
        return ''

    exact_match = ''
    base_match = ''
    if kbd_model_map and os.path.exists(kbd_model_map):
        with open(kbd_model_map, encoding='utf-8') as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith('#'):
                    continue
                cols = line.split()
                if len(cols) < 4:
                    continue
                console_map, xlayouts, _, xvariant = cols[:4]
                if not SAFE_NAME.match(console_map):
                    continue
                if layout not in xlayouts.split(','):
                    continue
                if variant and xvariant == variant and not exact_match:
                    exact_match = console_map
                elif xvariant == '-' and not base_match:
                    base_match = console_map

    if exact_match:
        return exact_match
    if base_match:
        return base_match
    if _has_console_keymap(layout, keymaps_dir=keymaps_dir):
        return layout
    return ''


def vconsole_conf_text(keymap, layout='', variant=''):
    """Render /etc/vconsole.conf lines for the resolved keymap."""
    lines = []
    if keymap and SAFE_NAME.match(keymap):
        lines.append(f'KEYMAP={keymap}')
    if layout and SAFE_NAME.match(layout):
        lines.append(f'XKBLAYOUT={layout}')
    if variant and SAFE_NAME.match(variant):
        lines.append(f'XKBVARIANT={variant}')
    return ('\n'.join(lines) + '\n') if lines else ''


def apply_boot_keymap(kargs, keymap):
    """Return kargs with vconsole.keymap=<keymap> set for non-default keymaps."""
    cleaned = [a for a in kargs if not a.startswith('vconsole.keymap=')]
    if keymap and keymap != 'us' and SAFE_NAME.match(keymap):
        cleaned.append(f'vconsole.keymap={keymap}')
    return cleaned
