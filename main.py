#!/usr/bin/env python3
import os
import sys
import zlib
import struct
import math

# --- PATHS ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SERIF_DISPLAY_PATH = os.path.join(SCRIPT_DIR, "serif-display.txt")
SERIF_BODY_PATH = os.path.join(SCRIPT_DIR, "serif-body.txt")
FONT_5X7_PATH = os.path.join(SCRIPT_DIR, "font_5x7.txt")

# --- COLORS ---
BG_COLOR = (249, 246, 240)      # Warm off-white newsprint
BLACK = (26, 26, 26)          # Dark ink
RED = (192, 57, 43)           # Accent red
NAVY = (27, 42, 74)           # Dark navy for strips/boxes
GRAY = (120, 120, 120)        # Muted gray
LIGHT_GRAY = (225, 220, 210)  # Borders / card bg
WHITE = (255, 255, 255)
BLUE = (41, 128, 185)
GREEN = (39, 174, 96)

# --- FONT LOADERS ---
def load_serif_font(filepath):
    glyphs = {}
    if not os.path.exists(filepath):
        return glyphs, 0
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f if line.strip()]
    if not lines:
        return glyphs, 0
    header = lines[0]
    height = int(header.split()[-1])
    
    i = 1
    while i < len(lines):
        line = lines[i]
        if line.startswith("GLYPH"):
            parts = line.split()
            width_idx = parts.index("WIDTH")
            char_parts = parts[1:width_idx]
            char = " ".join(char_parts)
            if char == "SPACE":
                char = " "
            elif len(char) >= 2 and char.startswith('"') and char.endswith('"'):
                char = char[1:-1]
            elif char == '""':
                char = '"'
            
            width = int(parts[width_idx + 1])
            i += 1
            rows = []
            while i < len(lines) and not lines[i].startswith("GLYPH"):
                rows.append(lines[i])
                i += 1
            glyphs[char] = (width, height, rows)
        else:
            i += 1
    return glyphs, height

def load_5x7_font(filepath):
    ns = {}
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            exec(f.read(), ns)
    return ns.get('FONT_5X7', {})

# --- CANVAS & DRAWING PRIMITIVES ---
WIDTH, HEIGHT = 1024, 1024

def create_canvas(w, h, color):
    r, g, b = color
    data = bytearray(w * h * 3)
    for i in range(0, len(data), 3):
        data[i] = r
        data[i+1] = g
        data[i+2] = b
    return data

def set_pixel(canvas, img_w, img_h, x, y, color):
    if 0 <= x < img_w and 0 <= y < img_h:
        idx = (y * img_w + x) * 3
        canvas[idx] = color[0]
        canvas[idx+1] = color[1]
        canvas[idx+2] = color[2]

def draw_rect(canvas, img_w, img_h, x0, y0, x1, y1, color):
    x0 = max(0, min(img_w, x0))
    x1 = max(0, min(img_w, x1))
    y0 = max(0, min(img_h, y0))
    y1 = max(0, min(img_h, y1))
    r, g, b = color
    for y in range(y0, y1):
        row_base = y * img_w * 3
        for x in range(x0, x1):
            idx = row_base + x * 3
            canvas[idx] = r
            canvas[idx+1] = g
            canvas[idx+2] = b

def draw_line(canvas, img_w, img_h, x0, y0, x1, y1, color, thickness=1):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    r, g, b = color
    while True:
        for wx in range(max(0, x - thickness // 2), min(img_w, x + (thickness + 1) // 2)):
            for wy in range(max(0, y - thickness // 2), min(img_h, y + (thickness + 1) // 2)):
                idx = (wy * img_w + wx) * 3
                canvas[idx] = r
                canvas[idx+1] = g
                canvas[idx+2] = b
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy

def draw_circle(canvas, img_w, img_h, cx, cy, r, color):
    rc, gc, bc = color
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if 0 <= x < img_w and 0 <= y < img_h:
                if (x - cx)**2 + (y - cy)**2 <= r**2:
                    idx = (y * img_w + x) * 3
                    canvas[idx] = rc
                    canvas[idx+1] = gc
                    canvas[idx+2] = bc

# --- FONT RENDERING ---
def get_glyph_pixel(glyph_data, r, c):
    width, height, rows = glyph_data
    if r < 0 or r >= height or c < 0 or c >= width:
        return False
    if r >= len(rows):
        return False
    row_str = rows[r]
    if not row_str:
        return False
    try:
        val = int(row_str, 16)
    except ValueError:
        return False
    total_bits = len(row_str) * 4
    bit_idx = total_bits - 1 - c
    if bit_idx < 0 or bit_idx >= total_bits:
        return False
    return (val >> bit_idx) & 1 == 1

def draw_serif_char(canvas, img_w, img_h, ch, x, y, glyphs, scale=1, spacing=1, color=(0,0,0)):
    if ch not in glyphs:
        ch = '?' if '?' in glyphs else ' '
    if ch not in glyphs:
        return 0
    width, height, rows = glyphs[ch]
    rc, gc, bc = color
    for r in range(height):
        for c in range(width):
            if get_glyph_pixel(glyphs[ch], r, c):
                for sy in range(scale):
                    for sx in range(scale):
                        px = x + c * scale + sx
                        py = y + r * scale + sy
                        set_pixel(canvas, img_w, img_h, px, py, (rc, gc, bc))
    return width * scale + spacing * scale

def draw_serif_text(canvas, img_w, img_h, text, x, y, glyphs, scale=1, spacing=1, color=(0,0,0)):
    cur_x = x
    for ch in text:
        if ch == '\n':
            continue
        char_w = draw_serif_char(canvas, img_w, img_h, ch, cur_x, y, glyphs, scale, spacing, color)
        cur_x += char_w
    return cur_x - x

def measure_serif_width(text, glyphs, scale=1, spacing=1):
    w = 0
    for ch in text:
        if ch in glyphs:
            gw = glyphs[ch][0]
            w += gw * scale + spacing * scale
        elif ch == ' ':
            if ' ' in glyphs:
                w += glyphs[' '][0] * scale + spacing * scale
            else:
                w += 15 * scale + spacing * scale
        else:
            w += 15 * scale + spacing * scale
    if text and w > 0:
        w -= spacing * scale
    return w

def wrap_text_serif(text, glyphs, max_w, scale=1, spacing=1):
    paragraphs = text.split('\n')
    all_lines = []
    for para in paragraphs:
        words = para.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            w = measure_serif_width(test_line, glyphs, scale, spacing)
            if w <= max_w or not current_line:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        all_lines.extend(lines)
    return all_lines

def draw_wrapped_serif(canvas, img_w, img_h, text, x, y, glyphs, color, max_w, scale=1, spacing=1, line_spacing=4, font_height=40):
    lines = wrap_text_serif(text, glyphs, max_w, scale, spacing)
    line_h = font_height * scale
    cur_y = y
    for line in lines:
        draw_serif_text(canvas, img_w, img_h, line, x, cur_y, glyphs, scale, spacing, color)
        cur_y += line_h + line_spacing
    return cur_y - y

# --- 5X7 FONT RENDERING ---
def sanitize_5x7(text, font_5x7=None):
    if not text:
        return ""
    text = text.replace('–', '-').replace('—', '-').upper()
    if font_5x7 is not None:
        cleaned = []
        for ch in text:
            if ch in font_5x7 or ch == '\n' or ch == ' ':
                cleaned.append(ch)
            else:
                cleaned.append('?' if '?' in font_5x7 else ' ')
        return "".join(cleaned)
    return text

def draw_5x7_char(canvas, img_w, img_h, ch, x, y, font_5x7, scale=1, spacing=1, color=(0,0,0), bold=False):
    ch = ch.upper()
    if ch not in font_5x7:
        ch = '?' if '?' in font_5x7 else ' '
    if ch not in font_5x7:
        return 5 * scale + spacing * scale
    glyph = font_5x7[ch]
    rc, gc, bc = color
    offsets = [0]
    if bold:
        offsets = [0, 1]
    for offset in offsets:
        for r, row_str in enumerate(glyph):
            for c, bit in enumerate(row_str):
                if bit == '1':
                    for sy in range(scale):
                        for sx in range(scale):
                            px = x + offset * scale + c * scale + sx
                            py = y + r * scale + sy
                            set_pixel(canvas, img_w, img_h, px, py, (rc, gc, bc))
    return 5 * scale + spacing * scale

def draw_5x7_text(canvas, img_w, img_h, text, x, y, font_5x7, scale=1, spacing=1, color=(0,0,0), bold=False):
    text = sanitize_5x7(text, font_5x7)
    cur_x = x
    for ch in text:
        if ch == '\n':
            continue
        char_w = draw_5x7_char(canvas, img_w, img_h, ch, cur_x, y, font_5x7, scale, spacing, color, bold)
        cur_x += char_w
    return cur_x - x

def measure_5x7_width(text, scale=1, spacing=1, font_5x7=None):
    text = sanitize_5x7(text, font_5x7)
    return len(text.replace('\n', '')) * (5 * scale + spacing * scale)

def wrap_text_5x7(text, max_w, scale=1, spacing=1, font_5x7=None):
    text = sanitize_5x7(text, font_5x7)
    paragraphs = text.split('\n')
    all_lines = []
    for para in paragraphs:
        words = para.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            w = measure_5x7_width(test_line, scale, spacing, font_5x7)
            if w <= max_w or not current_line:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        all_lines.extend(lines)
    return all_lines

def draw_wrapped_5x7(canvas, img_w, img_h, text, x, y, font_5x7, color, max_w, scale=1, spacing=1, line_spacing=3, bold=False):
    lines = wrap_text_5x7(text, max_w, scale, spacing, font_5x7)
    line_h = 7 * scale
    cur_y = y
    for line in lines:
        draw_5x7_text(canvas, img_w, img_h, line, x, cur_y, font_5x7, scale, spacing, color, bold)
        cur_y += line_h + line_spacing
    return cur_y - y

# --- ILLUSTRATION DRAWING HELPERS ---
def draw_illustration_tanker(canvas, w_img, h_img, x, y, w, h):
    draw_rect(canvas, w_img, h_img, x, y, x+w, y+h, (230, 235, 245))
    draw_rect(canvas, w_img, h_img, x, y+h-16, x+w, y+h, BLUE)
    for wx in range(x+6, x+w-12, 18):
        draw_line(canvas, w_img, h_img, wx, y+h-8, wx+8, y+h-8, WHITE, thickness=2)
    draw_rect(canvas, w_img, h_img, x+15, y+h-44, x+w-15, y+h-18, (50, 50, 60))
    for cx_off in range(x+25, x+w-25, 20):
        draw_rect(canvas, w_img, h_img, cx_off, y+h-56, cx_off+16, y+h-44, RED)
    draw_rect(canvas, w_img, h_img, x+w//2 - 10, y+h-66, x+w//2 + 10, y+h-56, (200, 200, 200))
    draw_circle(canvas, w_img, h_img, x+w//2, y+h-60, 8, RED)

def draw_illustration_server(canvas, w_img, h_img, x, y, w, h):
    draw_rect(canvas, w_img, h_img, x, y, x+w, y+h, (240, 242, 245))
    for ry in [y+8, y+28, y+48]:
        draw_rect(canvas, w_img, h_img, x+12, ry, x+w-12, ry+16, (40, 45, 55))
        for lx in range(x+20, x+w-24, 12):
            draw_circle(canvas, w_img, h_img, lx, ry+8, 2, GREEN)
        draw_circle(canvas, w_img, h_img, x+w-18, ry+8, 2, RED)
    draw_circle(canvas, w_img, h_img, x+w//2, y+h//2, 12, RED)
    draw_line(canvas, w_img, h_img, x+w//2, y+h//2 - 6, x+w//2, y+h//2 + 2, WHITE, thickness=2)

def draw_illustration_parliament(canvas, w_img, h_img, x, y, w, h):
    draw_rect(canvas, w_img, h_img, x, y, x+w, y+h, (245, 245, 240))
    cx, cy = x + w//2, y + h - 6
    r = w // 2 - 10
    for i in range(55):
        angle = math.pi * (i / 54.0)
        sx = int(cx - r * math.cos(angle))
        sy = int(cy - (r * 0.7) * math.sin(angle))
        draw_circle(canvas, w_img, h_img, sx, sy, 2, RED)
    for i in range(48):
        angle = math.pi * (i / 47.0)
        sx = int(cx - (r - 8) * math.cos(angle))
        sy = int(cy - ((r - 8) * 0.7) * math.sin(angle))
        draw_circle(canvas, w_img, h_img, sx, sy, 2, BLUE)

# --- PNG WRITER ---
def crc32(data):
    return zlib.crc32(data) & 0xffffffff

def write_png(filepath, width, height, rgb_data):
    scanline_len = width * 3 + 1
    raw_scanlines = bytearray(scanline_len * height)
    for y in range(height):
        row_offset_src = y * width * 3
        row_offset_dest = y * scanline_len
        raw_scanlines[row_offset_dest] = 0
        raw_scanlines[row_offset_dest+1 : row_offset_dest+scanline_len] = rgb_data[row_offset_src : row_offset_src + width * 3]
    
    compressed = zlib.compress(raw_scanlines, level=6)
    
    chunks = []
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    chunks.append(b"IHDR" + ihdr_data)
    chunks.append(b"IDAT" + compressed)
    chunks.append(b"IEND" + b"")
    
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        for cdata in chunks:
            ctype = cdata[:4]
            cpayload = cdata[4:]
            length = len(cpayload)
            f.write(struct.pack(">I", length))
            f.write(ctype)
            f.write(cpayload)
            crc = crc32(ctype + cpayload)
            f.write(struct.pack(">I", crc))

# --- MAIN RENDERER ---
def render():
    serif_display, display_h = load_serif_font(SERIF_DISPLAY_PATH)
    serif_body, body_h = load_serif_font(SERIF_BODY_PATH)
    font_5x7 = load_5x7_font(FONT_5X7_PATH)
    
    canvas = create_canvas(WIDTH, HEIGHT, BG_COLOR)
    
    # 1. Top bar (y: 0 to 28)
    draw_rect(canvas, WIDTH, HEIGHT, 0, 0, WIDTH, 28, NAVY)
    draw_5x7_text(canvas, WIDTH, HEIGHT, "THE DAY'S NEWS, WORLDWIDE", 12, 8, font_5x7, scale=2, spacing=1, color=WHITE, bold=False)
    tr_text = "36 STORIES - 10 REGIONS - FRI 27 NOV 2026"
    tr_w = measure_5x7_width(tr_text, scale=2, spacing=1, font_5x7=font_5x7)
    draw_5x7_text(canvas, WIDTH, HEIGHT, tr_text, WIDTH - 12 - tr_w, 8, font_5x7, scale=2, spacing=1, color=WHITE, bold=False)

    # 2. Masthead (y: 28 to 88)
    draw_rect(canvas, WIDTH, HEIGHT, 0, 28, WIDTH, 88, BG_COLOR)
    draw_serif_text(canvas, WIDTH, HEIGHT, "Friday 27 November 2026", 16, 36, serif_display, scale=1, spacing=1, color=BLACK)

    # 3. Subhead red strip (y: 88 to 112)
    draw_rect(canvas, WIDTH, HEIGHT, 0, 88, WIDTH, 112, RED)
    subhead_text = "TOP: US STRIKES GULF - CLOUD BREACH - NZ ELECTION 65/130"
    draw_5x7_text(canvas, WIDTH, HEIGHT, subhead_text, 12, 94, font_5x7, scale=2, spacing=1, color=WHITE, bold=False)

    # 4. Region pills bar (y: 112 to 136)
    draw_rect(canvas, WIDTH, HEIGHT, 0, 112, WIDTH, 136, LIGHT_GRAY)
    regions_text = "REGIONS: EUR(7) ME(6) AF(3) S.ASIA(2) E.ASIA(4) SE(1) OCE(3) N.AM(4) LAT(3) WLD(3)"
    draw_5x7_text(canvas, WIDTH, HEIGHT, regions_text, 12, 118, font_5x7, scale=2, spacing=1, color=BLACK, bold=False)
    draw_line(canvas, WIDTH, HEIGHT, 0, 136, WIDTH, 136, BLACK, thickness=2)

    # 5. Dark UTC Timeline Strip (y: 136 to 160)
    draw_rect(canvas, WIDTH, HEIGHT, 0, 136, WIDTH, 160, NAVY)
    timeline_text = "TIMELINE: 00:20 LULA | 05:04 NZ | 07:00 CHINA | 09:33 INDIA | 14:00 CLOUD"
    draw_5x7_text(canvas, WIDTH, HEIGHT, timeline_text, 12, 142, font_5x7, scale=2, spacing=0, color=WHITE, bold=False)
    draw_line(canvas, WIDTH, HEIGHT, 0, 160, WIDTH, 160, BLACK, thickness=2)

    # 6. Three Large Hero Cards (y: 164 to 444)
    heroes = [
        {
            "x": 12, "w": 324, "banner_color": RED,
            "banner": "H1 - MIDDLE EAST - OFFICIAL",
            "ill": lambda cx, cy, cw, ch: draw_illustration_tanker(canvas, WIDTH, HEIGHT, cx, cy, cw, ch),
            "headline": "US DISABLES SHIP IN GULF",
            "body": "US disabled Pacific Archer in Gulf; crew safe.",
            "why": "WHY: HORMUZ TENSIONS RISE",
            "source": "SRC: CENTCOM / REUTERS"
        },
        {
            "x": 350, "w": 324, "banner_color": NAVY,
            "banner": "H2 - NORTH AMERICA - CLAIM",
            "ill": lambda cx, cy, cw, ch: draw_illustration_server(canvas, WIDTH, HEIGHT, cx, cy, cw, ch),
            "headline": "USAF CLOUD BREACHED",
            "body": "USAF Cloud One breached; theft unconfirmed.",
            "why": "WHY: EXPOSES MIL LOGISTICS",
            "source": "SRC: REUTERS EXCLUSIVE"
        },
        {
            "x": 688, "w": 324, "banner_color": GREEN,
            "banner": "H3 - OCEANIA - OFFICIAL",
            "ill": lambda cx, cy, cw, ch: draw_illustration_parliament(canvas, WIDTH, HEIGHT, cx, cy, cw, ch),
            "headline": "NZ ELECTION: 65 / 130",
            "body": "Centre-right wins 65 seats, one short of majority.",
            "why": "WHY: KINGMAKER DECIDES GOVT",
            "source": "SRC: AP / REUTERS"
        }
    ]

    for h in heroes:
        cx, cw = h["x"], h["w"]
        cy = 164
        ch = 280
        draw_rect(canvas, WIDTH, HEIGHT, cx, cy, cx+cw, cy+ch, WHITE)
        
        cur_y = cy
        draw_rect(canvas, WIDTH, HEIGHT, cx, cur_y, cx+cw, cur_y+22, h["banner_color"])
        draw_5x7_text(canvas, WIDTH, HEIGHT, h["banner"], cx+6, cur_y+5, font_5x7, scale=2, spacing=0, color=WHITE, bold=False)
        cur_y += 22
        
        h["ill"](cx+6, cur_y+4, cw-12, 60)
        cur_y += 68
        
        h_h = draw_wrapped_serif(canvas, WIDTH, HEIGHT, h["headline"], cx+6, cur_y, serif_display, BLACK, cw-12, scale=1, spacing=1, line_spacing=2, font_height=26)
        cur_y += h_h + 4
        
        b_h = draw_wrapped_serif(canvas, WIDTH, HEIGHT, h["body"], cx+6, cur_y, serif_body, BLACK, cw-12, scale=1, spacing=1, line_spacing=2, font_height=18)
        cur_y += b_h + 4
        
        draw_5x7_text(canvas, WIDTH, HEIGHT, h["why"], cx+6, cur_y, font_5x7, scale=2, spacing=0, color=NAVY, bold=False)
        cur_y += 16
        
        draw_5x7_text(canvas, WIDTH, HEIGHT, h["source"], cx+6, cur_y, font_5x7, scale=2, spacing=0, color=GRAY, bold=False)

    # Divider line around y 448
    draw_line(canvas, WIDTH, HEIGHT, 12, 448, WIDTH-12, 448, BLACK, thickness=2)

    # Mids header y 452 to 478
    draw_rect(canvas, WIDTH, HEIGHT, 12, 452, WIDTH-12, 478, LIGHT_GRAY)
    draw_5x7_text(canvas, WIDTH, HEIGHT, "MAJOR STORIES & MARKETS (ITEMS 4 TO 16)", 20, 458, font_5x7, scale=2, spacing=0, color=BLACK, bold=False)

    mids_data = [
        ("4. EAST ASIA - CHINA STOCKS", "CSI 300 best day (+4.2%) after State Council pledge."),
        ("5. EUROPE - RUSSIA DRONES", "155 launched, 110 downed, power out in 6 regions."),
        ("6. EUROPE - GERMANY BUDGET", "EUR556bn for 2027 passes (317-260 vote)."),
        ("7. AFRICA - KENYA CULT", "Pastor Paul Mackenzie guilty in 123 deaths."),
        ("8. N.AMERICA - CANADA BILL 21", "Court upholds public servant symbols ban."),
        ("9. WORLD - UN HUNGER", "16 hotspots face worsening famine risk."),
        ("10. M.EAST - HORMUZ CLAIM", "IRGC navy claims tanker hit unauthorised route."),
        ("11. ASIA - SKATING RECORD", "Malinin skates 114.81 short programme at NHK."),
        ("12. SE ASIA - INDONESIA MINE", "Search for 14 trapped miners called off."),
        ("13. M.EAST - GAZA CLINIC", "MSF clinic hit, 2 staff killed in strike."),
        ("14. N.AMERICA - WALL ST", "S&P 500 caps best week in 19 months (+1.6%)."),
        ("15. LATIN AM - BRAZIL JOBLESS", "Unemployment matches record low at 5.1%."),
        ("16. S.ASIA - INDIA PARLIAMENT", "Cabinet backs 50% larger Lok Sabha.")
    ]

    col_w = 324
    rows = []
    for i in range(0, len(mids_data), 3):
        rows.append(mids_data[i:i+3])

    cur_y = 482
    for row_items in rows:
        row_h = 56
        for c_col, (header, text) in enumerate(row_items):
            cx = 12 + c_col * 338
            draw_rect(canvas, WIDTH, HEIGHT, cx, cur_y, cx + col_w, cur_y + row_h, WHITE)
            draw_5x7_text(canvas, WIDTH, HEIGHT, header, cx + 6, cur_y + 4, font_5x7, scale=2, spacing=0, color=RED, bold=False)
            
            body_lines = wrap_text_5x7(text, col_w - 12, scale=2, spacing=0, font_5x7=font_5x7)
            body_y = cur_y + 20
            for line in body_lines[:2]:
                draw_5x7_text(canvas, WIDTH, HEIGHT, line, cx + 6, body_y, font_5x7, scale=2, spacing=0, color=BLACK, bold=False)
                body_y += 16
        
        cur_y += row_h

    mids_end_y = 766
    draw_line(canvas, WIDTH, HEIGHT, 12, mids_end_y, WIDTH-12, mids_end_y, BLACK, thickness=2)

    # 8. Bottom Section (y: 770 to 996)
    bottom_start_y = 770

    # Day in Numbers Box (x: 12 to 336, y: 770 to 884)
    nums_box_y1 = 770
    nums_box_y2 = 884
    draw_rect(canvas, WIDTH, HEIGHT, 12, nums_box_y1, 336, nums_box_y2, NAVY)
    draw_5x7_text(canvas, WIDTH, HEIGHT, "THE DAY IN NUMBERS", 20, nums_box_y1 + 8, font_5x7, scale=2, spacing=0, color=WHITE, bold=False)
    nums_text = "65 SEATS NZ | +4.2% CSI 300\n155 DRONES | EUR556BN\n16 HUNGER | $9.7B FRIDAY"
    draw_wrapped_5x7(canvas, WIDTH, HEIGHT, nums_text, 20, nums_box_y1 + 30, font_5x7, WHITE, 308, scale=2, spacing=0, line_spacing=4, bold=False)

    # Date Check Box (x: 12 to 336, y: 890 to 996)
    date_box_y1 = 890
    date_box_y2 = 996
    draw_rect(canvas, WIDTH, HEIGHT, 12, date_box_y1, 336, date_box_y2, (255, 235, 235))
    draw_rect(canvas, WIDTH, HEIGHT, 12, date_box_y1, 336, date_box_y1 + 22, RED)
    draw_5x7_text(canvas, WIDTH, HEIGHT, "DATE CHECK: EXCLUDED", 18, date_box_y1 + 4, font_5x7, scale=2, spacing=0, color=WHITE, bold=False)
    date_text = "EXCL: EU SUMMIT, STORM, ECB, KUWAIT, JAZAN, GAZA.\nPENDING: TAIWAN, SPAIN."
    draw_wrapped_5x7(canvas, WIDTH, HEIGHT, date_text, 18, date_box_y1 + 28, font_5x7, BLACK, 308, scale=2, spacing=0, line_spacing=4, bold=False)

    # Also On (17-36) (x: 350 to 1012, y: 770 to 996) in 2 columns
    also_on_y1 = 770
    also_on_y2 = 996
    draw_rect(canvas, WIDTH, HEIGHT, 350, also_on_y1, 1012, also_on_y2, WHITE)
    draw_rect(canvas, WIDTH, HEIGHT, 350, also_on_y1, 1012, also_on_y1 + 24, LIGHT_GRAY)
    draw_5x7_text(canvas, WIDTH, HEIGHT, "ALSO ON FRIDAY 27 NOV 2026 (17-36)", 360, also_on_y1 + 4, font_5x7, scale=2, spacing=0, color=BLACK, bold=False)

    also_on_items = [
        "17. LATIN AM - Mexico protests",
        "18. EUROPE - UK benefits down",
        "19. S.ASIA - Delhi rescues 164",
        "20. ASIA - Orders shift $254M",
        "21. ASIA - Myanmar skips ICJ",
        "22. LAT AM - Lula names chief",
        "23. EUR - Spain vote Sunday",
        "24. WLD - Black Friday $9.7B",
        "25. WLD - Brent crude $97",
        "26. TECH - Musk 1M satellites",
        "27. TECH - US chip curbs AI",
        "28. ASIA - CPTPP talks UAE",
        "29. AFRICA - Niger kills 13",
        "30. AFRICA - Nigeria kills 17",
        "31. N.AM - Trump warns Putin",
        "32. M.EAST - Iraq militias",
        "33. S.ASIA - Karachi toll 8",
        "34. EUROPE - 8 dead Canaries",
        "35. ASIA - India UAE defence",
        "36. AFRICA - Morocco $222M"
    ]

    col1_items = also_on_items[:10]
    col2_items = also_on_items[10:]

    for i, item in enumerate(col1_items):
        draw_5x7_text(canvas, WIDTH, HEIGHT, item, 360, also_on_y1 + 30 + i * 20, font_5x7, scale=2, spacing=0, color=BLACK, bold=False)
    for i, item in enumerate(col2_items):
        draw_5x7_text(canvas, WIDTH, HEIGHT, item, 688, also_on_y1 + 30 + i * 20, font_5x7, scale=2, spacing=0, color=BLACK, bold=False)

    # 9. Footer (y: 996 to 1024)
    draw_rect(canvas, WIDTH, HEIGHT, 0, 996, WIDTH, 1024, NAVY)
    footer_text = "STATUS: OFF | REP | REC | CLAIM"
    draw_5x7_text(canvas, WIDTH, HEIGHT, footer_text, 12, 1004, font_5x7, scale=2, spacing=0, color=WHITE, bold=False)
    signoff = "36 STORIES | 27 NOV 2026"
    signoff_w = measure_5x7_width(signoff, scale=2, spacing=0, font_5x7=font_5x7)
    draw_5x7_text(canvas, WIDTH, HEIGHT, signoff, WIDTH - 12 - signoff_w, 1004, font_5x7, scale=2, spacing=0, color=WHITE, bold=False)

    # Output path
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    out_path = os.path.join(output_dir, "out.png")
    write_png(out_path, WIDTH, HEIGHT, canvas)
    print("DONE")

if __name__ == '__main__':
    render()
