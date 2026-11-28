#!/usr/bin/env python3
import hashlib
import os
import struct
import zlib
from PIL import Image, ImageDraw, ImageFont

# --- CONSTANTS & FONT PATHS ---
WIDTH, HEIGHT = 2048, 2048
FONT_SERIF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DejaVuSerif-Bold.ttf")
if not os.path.exists(FONT_SERIF):
    FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

FONT_SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DejaVuSans-Bold.ttf")
if not os.path.exists(FONT_SANS):
    FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Colors
BG_COLOR = (249, 246, 240)      # Warm off-white newsprint
BLACK = (26, 26, 26)          # Dark ink
RED = (192, 57, 43)           # Accent red
NAVY = (27, 42, 74)           # Dark navy for strips/boxes
GRAY = (120, 120, 120)        # Muted gray
LIGHT_GRAY = (225, 220, 210)  # Borders / card bg
WHITE = (255, 255, 255)
BLUE = (41, 128, 185)
GREEN = (39, 174, 96)

def load_fonts():
    try:
        font_serif_84 = ImageFont.truetype(FONT_SERIF, 84)
        font_serif_66 = ImageFont.truetype(FONT_SERIF, 66)
        font_serif_40 = ImageFont.truetype(FONT_SERIF, 40)
        font_serif_36 = ImageFont.truetype(FONT_SERIF, 36)
        font_serif_26 = ImageFont.truetype(FONT_SERIF, 26)
        
        font_sans_26 = ImageFont.truetype(FONT_SANS, 26)
        font_sans_22 = ImageFont.truetype(FONT_SANS, 22)
        font_sans_20 = ImageFont.truetype(FONT_SANS, 20)
    except IOError:
        # Fallback to default if needed, though DejaVu is expected
        font_serif_84 = font_serif_66 = font_serif_40 = font_serif_36 = font_serif_26 = ImageFont.load_default()
        font_sans_26 = font_sans_22 = font_sans_20 = ImageFont.load_default()
    return {
        'serif_84': font_serif_84,
        'serif_66': font_serif_66,
        'serif_40': font_serif_40,
        'serif_36': font_serif_36,
        'serif_26': font_serif_26,
        'sans_26': font_sans_26,
        'sans_22': font_sans_22,
        'sans_20': font_sans_20,
    }

def wrap_text(draw, text, font, max_w):
    paragraphs = text.split('\n')
    all_lines = []
    for para in paragraphs:
        words = para.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            # Use getlength if available, otherwise textbbox
            if hasattr(font, 'getlength'):
                w = font.getlength(test_line)
            else:
                bbox = draw.textbbox((0, 0), test_line, font=font)
                w = bbox[2] - bbox[0]
            if w <= max_w or not current_line:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        all_lines.extend(lines)
    return all_lines

def draw_wrapped_text(draw, text, x, y, font, fill, max_w, line_spacing=6):
    lines = wrap_text(draw, text, font, max_w)
    cur_y = y
    # Get font height
    sample_bbox = draw.textbbox((0, 0), "Ag", font=font)
    font_h = sample_bbox[3] - sample_bbox[1]
    for line in lines:
        draw.text((x, cur_y), line, font=font, fill=fill)
        cur_y += font_h + line_spacing
    return cur_y - y

# --- ILLUSTRATION DRAWING HELPERS ---
def draw_illustration_tanker(draw, x, y, w, h):
    # Tanker at sea
    draw.rectangle([x, y, x+w, y+h], fill=(230, 235, 245))
    # Wavy sea
    draw.rectangle([x, y+h-36, x+w, y+h], fill=BLUE)
    for wx in range(x+10, x+w-20, 30):
        draw.line([wx, y+h-36, wx+16, y+h-36], fill=WHITE, width=4)
    # Hull
    draw.rectangle([x+30, y+h-96, x+w-30, y+h-44], fill=(50, 50, 60))
    # Containers on deck
    for cx_off in range(x+50, x+w-50, 36):
        draw.rectangle([cx_off, y+h-130, cx_off+28, y+h-96], fill=RED)
    # Superstructure / bridge
    draw.rectangle([x+w//2 - 24, y+h-156, x+w//2 + 24, y+h-130], fill=(200, 200, 200))
    # Smoke / explosion
    draw.ellipse([x+w//2 - 20, y+h-146, x+w//2 + 20, y+h-106], fill=RED)
    draw.ellipse([x+w//2 - 10, y+h-136, x+w//2 + 10, y+h-116], fill=(255, 255, 0))

def draw_illustration_server(draw, x, y, w, h):
    draw.rectangle([x, y, x+w, y+h], fill=(240, 242, 245))
    for ry in [y+24, y+76, y+128]:
        draw.rectangle([x+30, ry, x+w-30, ry+40], fill=(40, 45, 55))
        for lx in range(x+50, x+w-60, 20):
            draw.ellipse([lx-4, ry+16, lx+4, ry+24], fill=GREEN)
        draw.ellipse([x+w-44, ry+16, x+w-36, ry+24], fill=RED)
    # Warning icon
    draw.ellipse([x+w//2 - 32, y+h//2 - 32, x+w//2 + 32, y+h//2 + 32], fill=RED)
    draw.text((x+w//2 - 10, y+h//2 - 22), "!", fill=WHITE, font=ImageFont.truetype(FONT_SANS, 48))

def draw_illustration_parliament(draw, x, y, w, h):
    draw.rectangle([x, y, x+w, y+h], fill=(245, 245, 240))
    cx, cy = x + w//2, y + h - 16
    r = w // 2 - 24
    for i in range(65):
        angle = math.pi * (i / 64.0)
        sx = int(cx - r * math.cos(angle))
        sy = int(cy - (r * 0.75) * math.sin(angle))
        draw.ellipse([sx-3, sy-3, sx+3, sy+3], fill=RED)
    for i in range(58):
        angle = math.pi * (i / 57.0)
        sx = int(cx - (r - 20) * math.cos(angle))
        sy = int(cy - ((r - 20) * 0.75) * math.sin(angle))
        draw.ellipse([sx-3, sy-3, sx+3, sy+3], fill=BLUE)

import math

def render_newspaper():
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    fonts = load_fonts()

    # 1. Top bar
    draw.rectangle([0, 0, WIDTH, 56], fill=NAVY)
    draw.text((24, 16), "THE DAY'S NEWS, WORLDWIDE", font=fonts['sans_22'], fill=WHITE)
    tr_text = "36 STORIES - 10 REGIONS - FRIDAY 27 NOV 2026"
    tr_w = fonts['sans_22'].getlength(tr_text) if hasattr(fonts['sans_22'], 'getlength') else 500
    draw.text((WIDTH - 16 - tr_w, 16), tr_text, font=fonts['sans_22'], fill=WHITE)

    # 2. Masthead
    draw.rectangle([0, 56, WIDTH, 170], fill=BG_COLOR)
    # Masthead text with at least 16px margin on the right
    draw.text((32, 72), "Friday 27 November 2026", font=fonts['serif_84'], fill=BLACK)

    # Subhead red line
    draw.rectangle([0, 170, WIDTH, 216], fill=RED)
    draw.text((24, 184), "TOP STORIES: US STRIKES BLOCKADE RUNNER IN GULF  -  USAF CLOUD ONE BREACHED  -  NZ ELECTION DEADLOCK: 65 OF 130", font=fonts['sans_20'], fill=WHITE)

    # 3. Region pills bar
    draw.rectangle([0, 216, WIDTH, 268], fill=LIGHT_GRAY)
    regions_text = "REGIONS: EUROPE (7)  -  MIDDLE EAST (6)  -  AFRICA (3)  -  SOUTH ASIA (2)  -  EAST ASIA (4)  -  SE ASIA (1)  -  OCEANIA (3)  -  N. AMERICA (4)  -  LATIN AMERICA (3)  -  WORLD (3)"
    draw.text((24, 230), regions_text, font=fonts['sans_20'], fill=BLACK)
    draw.line([0, 268, WIDTH, 268], fill=BLACK, width=2)

    # 4. Dark UTC Timeline Strip
    draw.rectangle([0, 268, WIDTH, 324], fill=NAVY)
    timeline_text = "UTC TIMELINE: 00:20 Lula | 05:04 NZ Final | 07:00 China Close | 09:33 India Rescue | 11:49 Niger | 14:00 Cloud One | 17:57 Pacific Archer | 18:00 Wall St"
    draw.text((24, 284), timeline_text, font=fonts['sans_20'], fill=WHITE)
    draw.line([0, 324, WIDTH, 324], fill=BLACK, width=2)

    # 5. Three Large Hero Cards (y: 330 to 910)
    # Hero 1 (x: 24 to 672)
    draw.rectangle([24, 330, 672, 910], fill=WHITE)
    draw.rectangle([24, 330, 672, 376], fill=RED)
    draw.text((36, 342), "H1 - MIDDLE EAST - OFFICIAL", font=fonts['sans_22'], fill=WHITE)
    draw_illustration_tanker(draw, 40, 384, 616, 160)
    h1_h_h = draw_wrapped_text(draw, "US DISABLES SHIP IN GULF", 36, 556, fonts['serif_66'], BLACK, 620, line_spacing=4)
    h1_body = "US aircraft disabled M/V Pacific Archer in Gulf; crew safe."
    h1_body_y = 556 + h1_h_h + 6
    h1_body_h = draw_wrapped_text(draw, h1_body, 36, h1_body_y, fonts['serif_40'], BLACK, 620, line_spacing=4)
    h1_why_y = h1_body_y + h1_body_h + 12
    draw.text((36, h1_why_y), "WHY IT MATTERS: Hormuz tensions rise.", font=fonts['sans_20'], fill=NAVY)
    h1_source_y = h1_why_y + 32
    draw.text((36, h1_source_y), "SOURCE: CENTCOM / REUTERS", font=fonts['sans_20'], fill=GRAY)

    # Hero 2 (x: 696 to 1344)
    draw.rectangle([696, 330, 1344, 910], fill=WHITE)
    draw.rectangle([696, 330, 1344, 376], fill=NAVY)
    draw.text((708, 342), "H2 - NORTH AMERICA - CLAIM", font=fonts['sans_22'], fill=WHITE)
    draw_illustration_server(draw, 712, 384, 616, 160)
    h2_h_h = draw_wrapped_text(draw, "USAF CLOUD BREACHED", 708, 556, fonts['serif_66'], BLACK, 620, line_spacing=4)
    h2_body = "Hackers breached USAF Cloud One via software flaw; theft unconfirmed."
    h2_body_y = 556 + h2_h_h + 6
    h2_body_h = draw_wrapped_text(draw, h2_body, 708, h2_body_y, fonts['serif_40'], BLACK, 620, line_spacing=4)
    h2_why_y = h2_body_y + h2_body_h + 12
    draw.text((708, h2_why_y), "WHY IT MATTERS: Exposes military logistics.", font=fonts['sans_20'], fill=NAVY)
    h2_source_y = h2_why_y + 32
    draw.text((708, h2_source_y), "SOURCE: REUTERS EXCLUSIVE", font=fonts['sans_20'], fill=GRAY)

    # Hero 3 (x: 1368 to 2024)
    draw.rectangle([1368, 330, 2024, 910], fill=WHITE)
    draw.rectangle([1368, 330, 2024, 376], fill=GREEN)
    draw.text((1380, 342), "H3 - OCEANIA - OFFICIAL", font=fonts['sans_22'], fill=WHITE)
    draw_illustration_parliament(draw, 1384, 384, 616, 160)
    h3_h_h = draw_wrapped_text(draw, "NZ ELECTION: 65 OF 130", 1380, 556, fonts['serif_66'], BLACK, 620, line_spacing=4)
    h3_body = "Centre-right wins 65 seats, one short of 66."
    h3_body_y = 556 + h3_h_h + 6
    h3_body_h = draw_wrapped_text(draw, h3_body, 1380, h3_body_y, fonts['serif_40'], BLACK, 620, line_spacing=4)
    h3_why_y = h3_body_y + h3_body_h + 12
    draw.text((1380, h3_why_y), "WHY IT MATTERS: Kingmaker decides government.", font=fonts['sans_20'], fill=NAVY)
    h3_source_y = h3_why_y + 32
    draw.text((1380, h3_source_y), "SOURCE: AP / REUTERS", font=fonts['sans_20'], fill=GRAY)

    # Divider
    draw.rectangle([24, 924, WIDTH-24, 932], fill=BLACK)

    # 6. Mids Section (Items 4 to 16)
    draw.rectangle([24, 940, WIDTH-24, 984], fill=LIGHT_GRAY)
    draw.text((40, 952), "MAJOR STORIES & MARKETS (ITEMS 4 TO 16)", font=fonts['sans_22'], fill=BLACK)

    mids_data = [
        ("4. EAST ASIA - OFFICIAL", "China Stocks +4.2%: CSI 300 best day since 2024 after State Council pledge."),
        ("5. EUROPE - REPORTED", "Russia Drones: 155 launched, 110 downed, power out in 6 regions."),
        ("6. EUROPE - OFFICIAL", "Germany Budget: EUR556bn budget for 2027 passes (317-260 vote)."),
        ("7. AFRICA - OFFICIAL", "Kenya Cult Conviction: Starvation pastor Paul Mackenzie guilty in 123 deaths."),
        ("8. N. AMERICA - OFFICIAL", "Canada Bill 21: Supreme Court upholds Quebec public servant symbols ban."),
        ("9. WORLD - OFFICIAL", "UN Hunger Hotspots: 16 hotspots face worsening food insecurity & famine risk."),
        ("10. MIDDLE EAST - CLAIM", "Hormuz Mine Claim: IRGC navy claims tanker blew up on unauthorised route."),
        ("11. ASIA - OFFICIAL", "Malinin World Record: Skates historic 114.81 short programme at NHK Trophy."),
        ("12. SE ASIA - OFFICIAL", "Indonesia Mine Search: Search for 14 trapped miners in Bogor called off."),
        ("13. MIDDLE EAST - REPORTED", "Gaza Clinic Strike: Strike on MSF clinic kills 2 staff; IDF cites Hamas."),
        ("14. N. AMERICA - OFFICIAL", "Wall St Best Week: S&P 500 caps best week in 19 months (+1.6%)."),
        ("15. LATIN AMERICA - OFFICIAL", "Brazil Jobless Low: Unemployment rate matches record low at 5.1%."),
        ("16. SOUTH ASIA - OFFICIAL", "India Parliament: Cabinet backs 50% larger Lok Sabha.")
    ]

    col_w = 648
    for idx, (header, text) in enumerate(mids_data):
        c_col = idx % 3
        c_row = idx // 3
        cx = 24 + c_col * 672
        cy = 996 + c_row * 96
        draw.rectangle([cx, cy, cx + col_w, cy + 88], fill=WHITE)
        draw.text((cx + 12, cy + 8), header, font=fonts['sans_20'], fill=RED)
        draw_wrapped_text(draw, text, cx + 12, cy + 34, fonts['serif_26'], BLACK, col_w - 24, line_spacing=2)

    # Divider
    draw.rectangle([24, 1492, WIDTH-24, 1500], fill=BLACK)

    # 7. Bottom Section
    # Day in Numbers Box (x: 24 to 672, y: 1510 to 1760)
    draw.rectangle([24, 1510, 672, 1760], fill=NAVY)
    draw.text((40, 1528), "THE DAY IN NUMBERS", font=fonts['sans_22'], fill=WHITE)
    nums_text = "- 65 of 130 (NZ seats)\n- +4.2% (China CSI 300)\n- 155 drones (Russia strike)\n- EUR556bn (German budget)\n- 16 hunger hotspots\n- $9.7bn (Black Friday online)"
    draw.text((40, 1568), nums_text, font=fonts['sans_20'], fill=WHITE)

    # Date Check Box (x: 24 to 672, y: 1776 to 1965)
    draw.rectangle([24, 1776, 672, 1965], fill=(255, 235, 235))
    draw.rectangle([24, 1776, 672, 1820], fill=RED)
    draw.text((36, 1790), "DATE CHECK: EXCLUDED & NOT YET", font=fonts['sans_20'], fill=WHITE)
    date_text = "EXCLUDED (Thu 26): EU summit collapse, US storm outages, ECB pick, Kuwait drone, Jazan, Gaza Abu Nada, Congo Ebola, Kiir emergency.\nNOT YET: Taiwan Sat 28, Spain Sun 29."
    draw_wrapped_text(draw, date_text, 36, 1830, fonts['sans_20'], BLACK, 612, line_spacing=3)

    # Also On (17-36) (x: 696 to 2024, y: 1510 to 1960) in 2 columns
    draw.rectangle([696, 1510, 2024, 1960], fill=WHITE)
    draw.rectangle([696, 1510, 2024, 1556], fill=LIGHT_GRAY)
    draw.text((712, 1524), "ALSO ON FRIDAY 27 NOVEMBER 2026 (ITEMS 17 TO 36)", font=fonts['sans_22'], fill=BLACK)

    also_on_items = [
        "17. LATIN AMERICA - Mexico protests US tip line",
        "18. EUROPE - UK benefits sites down, payments OK",
        "19. SOUTH ASIA - Delhi police rescue 164 from fraud",
        "20. ASIA - Brands shift $254M orders from Bangladesh",
        "21. ASIA - Myanmar junta refuses ICJ genocide orders",
        "22. LATIN AMERICA - Lula names Trabuco finance minister",
        "23. EUROPE - Spain ends campaign for Sunday vote",
        "24. WORLD - Black Friday online sales hit $9.7B",
        "25. WORLD - Brent crude ~$97.71, weekly gain",
        "26. TECH - Musk plans 1M satellites for data centres",
        "27. TECH - US chip curbs threaten Chinese AI",
        "28. ASIA-PACIFIC - CPTPP opens talks with UAE, Indonesia",
        "29. AFRICA - Militants kill 13 soldiers in Niger",
        "30. AFRICA - Gunmen kill 17 villagers in Nigeria",
        "31. N. AMERICA - Trump tells Putin back off, G20 welcome",
        "32. MIDDLE EAST - Iraq cracks down on militias",
        "33. SOUTH ASIA - Karachi building toll 8, man rescued",
        "34. EUROPE - 8 dead on migrant boat off Canaries",
        "35. ASIA - India & UAE fast-track defence systems",
        "36. AFRICA - Morocco tourism to invest $222m in '27"
    ]

    col1_items = also_on_items[:10]
    col2_items = also_on_items[10:]

    for i, item in enumerate(col1_items):
        draw.text((712, 1572 + i * 38), item, font=fonts['sans_20'], fill=BLACK)
    for i, item in enumerate(col2_items):
        draw.text((1368, 1572 + i * 38), item, font=fonts['sans_20'], fill=BLACK)

    # 8. Footer (y: 1968 to 2048)
    draw.rectangle([0, 1968, WIDTH, HEIGHT], fill=NAVY)
    footer_text = "STATUS: OFFICIAL | REPORTED | ON RECORD | CLAIM"
    draw.text((24, 1992), footer_text, font=fonts['sans_20'], fill=WHITE)
    signoff = "36 stories: 27 Nov 2026. Drawn art."
    signoff_w = fonts['sans_20'].getlength(signoff) if hasattr(fonts['sans_20'], 'getlength') else 200
    draw.text((WIDTH - 24 - signoff_w, 1992), signoff, font=fonts['sans_20'], fill=WHITE)

    # Downsample to 1024x1024 with LANCZOS
    img_1024 = img.resize((1024, 1024), Image.Resampling.LANCZOS)
    img_1024.save("out.png")
    
    # 400px version
    img_400 = img.resize((400, 400), Image.Resampling.LANCZOS)
    img_400.save("out_400.png")

    # Crop checks as requested
    # 1. Crop top-right header (x 1380 to 2048, y 0 to 64) at 4x
    crop_tr = img.crop((1380, 0, 2048, 64))
    crop_tr.resize((crop_tr.width * 4, crop_tr.height * 4), Image.Resampling.NEAREST).save("crop_topright_4x.png")

    # 2. Crop DATE CHECK box at 3x
    crop_dc = img.crop((24, 1776, 672, 1965))
    crop_dc.resize((crop_dc.width * 3, crop_dc.height * 3), Image.Resampling.NEAREST).save("crop_datecheck_3x.png")

    # 3. Crop mids headline "China Stocks +4.2%: CSI 300" at 4x
    crop_mids = img.crop((24, 990, 672, 1100))
    crop_mids.resize((crop_mids.width * 4, crop_mids.height * 4), Image.Resampling.NEAREST).save("crop_mids_4x.png")

    # 4. Crop item 5 at 3x
    crop_i5 = img.crop((696, 996, 1344, 1084))
    crop_i5.resize((crop_i5.width * 3, crop_i5.height * 3), Image.Resampling.NEAREST).save("crop_item5_3x.png")

    # 5. Crop item 6 at 3x
    crop_i6 = img.crop((1368, 996, 2016, 1084))
    crop_i6.resize((crop_i6.width * 3, crop_i6.height * 3), Image.Resampling.NEAREST).save("crop_item6_3x.png")

if __name__ == '__main__':
    render_newspaper()
    
    with open("out.png", "rb") as f:
        data = f.read()
    h1 = hashlib.sha256(data).hexdigest()
    size = len(data)
    print(f"OUT_SHA256: {h1}")
    print(f"OUT_BYTES: {size}")
