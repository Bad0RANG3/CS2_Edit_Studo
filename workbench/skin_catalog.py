"""CS2 full skin catalog (offline curated + online full sync) and loadout exporter."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Any

from .config_manager import PRESETS_SKINS_DIR

CACHE_FILE = PRESETS_SKINS_DIR / "skins_cache.json"
LOADOUT_JSON_FILE = PRESETS_SKINS_DIR / "skins_loadout.json"
LOADOUT_CFG_FILE = PRESETS_SKINS_DIR / "skins_gen.cfg"

ONLINE_API_URLS = [
    "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/zh-CN/skins.json",
    "https://cdn.jsdelivr.net/gh/ByMykel/CSGO-API@main/public/api/zh-CN/skins.json",
]

# Official CS2 weapon/knife/glove defindex registry
WEAPONS: list[dict[str, Any]] = [
    # Rifles
    {"id": "weapon_ak47", "defindex": 7, "name": "AK-47", "cat": "rifles"},
    {"id": "weapon_m4a1", "defindex": 16, "name": "M4A4", "cat": "rifles"},
    {"id": "weapon_m4a1_silencer", "defindex": 60, "name": "M4A1 消音型", "cat": "rifles"},
    {"id": "weapon_awp", "defindex": 9, "name": "AWP", "cat": "rifles"},
    {"id": "weapon_ssg08", "defindex": 40, "name": "SSG 08", "cat": "rifles"},
    {"id": "weapon_aug", "defindex": 8, "name": "AUG", "cat": "rifles"},
    {"id": "weapon_sg556", "defindex": 39, "name": "SG 553", "cat": "rifles"},
    {"id": "weapon_famas", "defindex": 10, "name": "法玛斯", "cat": "rifles"},
    {"id": "weapon_galilar", "defindex": 13, "name": "加利尔 AR", "cat": "rifles"},
    {"id": "weapon_scar20", "defindex": 38, "name": "SCAR-20", "cat": "rifles"},
    {"id": "weapon_g3sg1", "defindex": 11, "name": "G3SG1", "cat": "rifles"},
    # Pistols
    {"id": "weapon_deagle", "defindex": 1, "name": "沙漠之鹰", "cat": "pistols"},
    {"id": "weapon_usp_silencer", "defindex": 61, "name": "USP 消音版", "cat": "pistols"},
    {"id": "weapon_glock", "defindex": 4, "name": "格洛克 18 型", "cat": "pistols"},
    {"id": "weapon_p250", "defindex": 36, "name": "P250", "cat": "pistols"},
    {"id": "weapon_fiveseven", "defindex": 3, "name": "FN57", "cat": "pistols"},
    {"id": "weapon_tec9", "defindex": 30, "name": "Tec-9", "cat": "pistols"},
    {"id": "weapon_cz75a", "defindex": 63, "name": "CZ75 自动手枪", "cat": "pistols"},
    {"id": "weapon_elite", "defindex": 2, "name": "双持贝瑞塔", "cat": "pistols"},
    {"id": "weapon_hkp2000", "defindex": 32, "name": "P2000", "cat": "pistols"},
    {"id": "weapon_revolver", "defindex": 64, "name": "R8 左轮手枪", "cat": "pistols"},
    # SMGs
    {"id": "weapon_mp9", "defindex": 34, "name": "MP9", "cat": "smgs"},
    {"id": "weapon_mac10", "defindex": 17, "name": "MAC-10", "cat": "smgs"},
    {"id": "weapon_mp7", "defindex": 33, "name": "MP7", "cat": "smgs"},
    {"id": "weapon_mp5sd", "defindex": 23, "name": "MP5-SD", "cat": "smgs"},
    {"id": "weapon_ump45", "defindex": 24, "name": "UMP-45", "cat": "smgs"},
    {"id": "weapon_p90", "defindex": 19, "name": "P90", "cat": "smgs"},
    {"id": "weapon_bizon", "defindex": 26, "name": "PP-野牛", "cat": "smgs"},
    # Heavy
    {"id": "weapon_nova", "defindex": 35, "name": "新星", "cat": "heavy"},
    {"id": "weapon_xm1014", "defindex": 25, "name": "XM1014", "cat": "heavy"},
    {"id": "weapon_mag7", "defindex": 27, "name": "MAG-7", "cat": "heavy"},
    {"id": "weapon_sawedoff", "defindex": 29, "name": "截短霰弹枪", "cat": "heavy"},
    {"id": "weapon_m249", "defindex": 14, "name": "M249", "cat": "heavy"},
    {"id": "weapon_negev", "defindex": 28, "name": "内格夫", "cat": "heavy"},
    # Knives
    {"id": "weapon_knife_karambit", "defindex": 507, "name": "爪子刀", "cat": "knives"},
    {"id": "weapon_knife_butterfly", "defindex": 515, "name": "蝴蝶刀", "cat": "knives"},
    {"id": "weapon_knife_m9_bayonet", "defindex": 508, "name": "M9 刺刀", "cat": "knives"},
    {"id": "weapon_bayonet", "defindex": 500, "name": "刺刀", "cat": "knives"},
    {"id": "weapon_knife_skeleton", "defindex": 525, "name": "骷髅匕首", "cat": "knives"},
    {"id": "weapon_knife_widowmaker", "defindex": 523, "name": "锯齿爪刀", "cat": "knives"},
    {"id": "weapon_knife_stiletto", "defindex": 522, "name": "短剑", "cat": "knives"},
    {"id": "weapon_knife_outdoor", "defindex": 521, "name": "流浪者匕首", "cat": "knives"},
    {"id": "weapon_knife_kukri", "defindex": 526, "name": "廓尔喀刀", "cat": "knives"},
    {"id": "weapon_knife_flip", "defindex": 505, "name": "折叠刀", "cat": "knives"},
    {"id": "weapon_knife_tactical", "defindex": 509, "name": "猎杀者匕首", "cat": "knives"},
    {"id": "weapon_knife_falchion", "defindex": 512, "name": "弯刀", "cat": "knives"},
    {"id": "weapon_knife_push", "defindex": 516, "name": "暗影双匕", "cat": "knives"},
    {"id": "weapon_knife_survival_bowie", "defindex": 514, "name": "鲍伊猎刀", "cat": "knives"},
    {"id": "weapon_knife_ursus", "defindex": 519, "name": "熊刀", "cat": "knives"},
    {"id": "weapon_knife_css", "defindex": 503, "name": "海豹短刀", "cat": "knives"},
    {"id": "weapon_knife_cord", "defindex": 517, "name": "系绳匕首", "cat": "knives"},
    {"id": "weapon_knife_canis", "defindex": 518, "name": "求生匕首", "cat": "knives"},
    {"id": "weapon_knife_gut", "defindex": 506, "name": "穿肠刀", "cat": "knives"},
    {"id": "weapon_knife_gypsy_jackknife", "defindex": 520, "name": "折刀", "cat": "knives"},
    # Gloves
    {"id": "sporty_gloves", "defindex": 5030, "name": "运动手套", "cat": "gloves"},
    {"id": "specialist_gloves", "defindex": 5034, "name": "专业手套", "cat": "gloves"},
    {"id": "slick_gloves", "defindex": 5031, "name": "驾驶手套", "cat": "gloves"},
    {"id": "leather_handwraps", "defindex": 5032, "name": "裹手", "cat": "gloves"},
    {"id": "motorcycle_gloves", "defindex": 5033, "name": "摩托手套", "cat": "gloves"},
    {"id": "hydra_gloves", "defindex": 5035, "name": "九头蛇手套", "cat": "gloves"},
    {"id": "studded_bloodhound_gloves", "defindex": 5027, "name": "血猎手套", "cat": "gloves"},
    {"id": "studded_brokenfang_gloves", "defindex": 4725, "name": "狂牙手套", "cat": "gloves"},
]

WEAPON_BY_ID = {w["id"]: w for w in WEAPONS}

# Curated built-in popular CS2 skins (works 100% offline before syncing full 2000+ online DB)
BUILTIN_SKINS: list[dict[str, Any]] = [
    # AK-47
    {"weapon_id": "weapon_ak47", "name": "野荷 | Wild Lotus", "paint_index": 724, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "火蛇 | Fire Serpent", "paint_index": 180, "min_float": 0.06, "max_float": 0.76, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "黄金藤蔓 | Gold Arabesque", "paint_index": 921, "min_float": 0.0, "max_float": 0.70, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "表面淬火 | Case Hardened", "paint_index": 44, "min_float": 0.0, "max_float": 1.0, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_ak47", "name": "火神 | Vulcan", "paint_index": 302, "min_float": 0.0, "max_float": 0.90, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "血腥运动 | Bloodsport", "paint_index": 639, "min_float": 0.0, "max_float": 0.45, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "水栽竹 | Hydroponic", "paint_index": 456, "min_float": 0.0, "max_float": 0.80, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_ak47", "name": "X 射线 | X-Ray", "paint_index": 1004, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "传承 | Inheritance", "paint_index": 1171, "min_float": 0.0, "max_float": 0.80, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_ak47", "name": "红线 | Redline", "paint_index": 282, "min_float": 0.10, "max_float": 0.70, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_ak47", "name": "二西莫夫 | Asiimov", "paint_index": 801, "min_float": 0.05, "max_float": 0.70, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    # AWP
    {"weapon_id": "weapon_awp", "name": "巨龙传说 | Dragon Lore", "paint_index": 344, "min_float": 0.0, "max_float": 0.70, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "永恒之枪 | Gungnir", "paint_index": 756, "min_float": 0.0, "max_float": 0.60, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "王子 | The Prince", "paint_index": 736, "min_float": 0.0, "max_float": 0.60, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "美杜莎 | Medusa", "paint_index": 446, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "沙漠九头蛇 | Desert Hydra", "paint_index": 819, "min_float": 0.0, "max_float": 0.60, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "渐变之色 | Fade", "paint_index": 1026, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "二西莫夫 | Asiimov", "paint_index": 279, "min_float": 0.18, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "雷击 | Lightning Strike", "paint_index": 51, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_awp", "name": "印花集 | Printstream", "paint_index": 1353, "min_float": 0.0, "max_float": 0.85, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    # M4A4
    {"weapon_id": "weapon_m4a1", "name": "咆哮 | Howl", "paint_index": 309, "min_float": 0.0, "max_float": 0.40, "rarity_name": "违禁", "rarity_color": "#e4ae39"},
    {"weapon_id": "weapon_m4a1", "name": "波塞冬 | Poseidon", "paint_index": 449, "min_float": 0.0, "max_float": 0.33, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_m4a1", "name": "荷鲁斯之眼 | Eye of Horus", "paint_index": 1255, "min_float": 0.0, "max_float": 0.70, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_m4a1", "name": "皇帝 | The Emperor", "paint_index": 844, "min_float": 0.0, "max_float": 0.80, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_m4a1", "name": "二西莫夫 | Asiimov", "paint_index": 255, "min_float": 0.18, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_m4a1", "name": "新黑色魅影 | Neo-Noir", "paint_index": 695, "min_float": 0.0, "max_float": 0.90, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    # M4A1-S
    {"weapon_id": "weapon_m4a1_silencer", "name": "印花集 | Printstream", "paint_index": 984, "min_float": 0.0, "max_float": 0.80, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_m4a1_silencer", "name": "欢迎来到丛林 | Welcome to the Jungle", "paint_index": 1001, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_m4a1_silencer", "name": "蓝磷 | Blue Phosphor", "paint_index": 1017, "min_float": 0.0, "max_float": 0.08, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_m4a1_silencer", "name": "热核花园 | Hot Rod", "paint_index": 445, "min_float": 0.0, "max_float": 0.08, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_m4a1_silencer", "name": "骑士 | Knight", "paint_index": 326, "min_float": 0.0, "max_float": 0.10, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_m4a1_silencer", "name": "渐变之色 | Fade", "paint_index": 1134, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    # Pistols
    {"weapon_id": "weapon_deagle", "name": "炽烈之炎 | Blaze", "paint_index": 37, "min_float": 0.0, "max_float": 0.08, "rarity_name": "受限", "rarity_color": "#8847ff"},
    {"weapon_id": "weapon_deagle", "name": "印花集 | Printstream", "paint_index": 962, "min_float": 0.0, "max_float": 0.80, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_deagle", "name": "翡翠巨蟒 | Emerald Jörmungandr", "paint_index": 757, "min_float": 0.0, "max_float": 0.60, "rarity_name": "受限", "rarity_color": "#8847ff"},
    {"weapon_id": "weapon_deagle", "name": "红色代号 | Code Red", "paint_index": 711, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_usp_silencer", "name": "印花集 | Printstream", "paint_index": 1142, "min_float": 0.0, "max_float": 0.85, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_usp_silencer", "name": "枪响人亡 | Kill Confirmed", "paint_index": 504, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_usp_silencer", "name": "白色阴影 | Whiteout", "paint_index": 1065, "min_float": 0.06, "max_float": 0.80, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_usp_silencer", "name": "猎户 | Orion", "paint_index": 313, "min_float": 0.0, "max_float": 0.50, "rarity_name": "保密", "rarity_color": "#d32ce6"},
    {"weapon_id": "weapon_glock", "name": "渐变之色 | Fade", "paint_index": 38, "min_float": 0.0, "max_float": 0.08, "rarity_name": "受限", "rarity_color": "#8847ff"},
    {"weapon_id": "weapon_glock", "name": "伽玛多普勒 (绿宝石) | Gamma Doppler Emerald", "paint_index": 1119, "min_float": 0.0, "max_float": 0.50, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_glock", "name": "子弹皇后 | Bullet Queen", "paint_index": 957, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    # Knives (popular finishes applied to Karambit, Butterfly, M9, Skeleton)
    {"weapon_id": "weapon_knife_karambit", "name": "多普勒 (蓝宝石) | Doppler Sapphire", "paint_index": 416, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_karambit", "name": "多普勒 (红宝石) | Doppler Ruby", "paint_index": 415, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_karambit", "name": "伽玛多普勒 (绿宝石) | Gamma Doppler Emerald", "paint_index": 568, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_karambit", "name": "渐变之色 | Fade", "paint_index": 38, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_karambit", "name": "渐变大理石 | Marble Fade", "paint_index": 413, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_karambit", "name": "表面淬火 | Case Hardened", "paint_index": 44, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_karambit", "name": "虎牙 | Tiger Tooth", "paint_index": 409, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_butterfly", "name": "伽玛多普勒 (绿宝石) | Gamma Doppler Emerald", "paint_index": 568, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_butterfly", "name": "多普勒 (红宝石) | Doppler Ruby", "paint_index": 415, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_butterfly", "name": "多普勒 (蓝宝石) | Doppler Sapphire", "paint_index": 416, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_butterfly", "name": "渐变之色 | Fade", "paint_index": 38, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_butterfly", "name": "传说 | Lore", "paint_index": 1106, "min_float": 0.0, "max_float": 0.65, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_butterfly", "name": "屠夫 | Slaughter", "paint_index": 59, "min_float": 0.01, "max_float": 0.26, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_m9_bayonet", "name": "多普勒 (红宝石) | Doppler Ruby", "paint_index": 415, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_m9_bayonet", "name": "伽玛多普勒 (绿宝石) | Gamma Doppler Emerald", "paint_index": 568, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_m9_bayonet", "name": "红网 | Crimson Web", "paint_index": 12, "min_float": 0.06, "max_float": 0.80, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_m9_bayonet", "name": "传说 | Lore", "paint_index": 562, "min_float": 0.0, "max_float": 0.65, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_skeleton", "name": "渐变之色 | Fade", "paint_index": 38, "min_float": 0.0, "max_float": 0.08, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    {"weapon_id": "weapon_knife_skeleton", "name": "表面淬火 | Case Hardened", "paint_index": 44, "min_float": 0.0, "max_float": 1.0, "rarity_name": "隐秘", "rarity_color": "#eb4b4b"},
    # Gloves
    {"weapon_id": "sporty_gloves", "name": "潘多拉之盒 | Pandora's Box", "paint_index": 10037, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "sporty_gloves", "name": "树篱迷宫 | Hedge Maze", "paint_index": 10038, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "sporty_gloves", "name": "迈阿密风云 | Vice", "paint_index": 10048, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "sporty_gloves", "name": "超导体 | Superconductor", "paint_index": 10018, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "sporty_gloves", "name": "弹弓 | Slingshot", "paint_index": 10073, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "sporty_gloves", "name": "夜行衣 | Nocts", "paint_index": 10074, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "specialist_gloves", "name": "深红和服 | Crimson Kimono", "paint_index": 10033, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "specialist_gloves", "name": "渐变之色 | Fade", "paint_index": 10063, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "slick_gloves", "name": "雪豹 | Snow Leopard", "paint_index": 10070, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "slick_gloves", "name": "王蛇 | King Snake", "paint_index": 10041, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
    {"weapon_id": "motorcycle_gloves", "name": "薄荷 | Spearmint", "paint_index": 10026, "min_float": 0.06, "max_float": 0.80, "rarity_name": "非凡", "rarity_color": "#e4ae39"},
]

SEED_PRESETS: list[dict[str, Any]] = [
    {"seed": 661, "label": "#661 淬火 1 号蓝顶 (AK)"},
    {"seed": 387, "label": "#387 爪子刀 1 号蓝宝石淬火"},
    {"seed": 321, "label": "#321 淬火顶级蓝"},
    {"seed": 412, "label": "#412 大理石 1 号冰火"},
    {"seed": 763, "label": "#763 满渐变 / 热门模板"},
    {"seed": 100, "label": "#100 红网中心大网"},
    {"seed": 0, "label": "#0 默认零号模板"},
]

POPULAR_STICKERS: list[dict[str, Any]] = [
    {"id": 76, "name": "Titan (全息) | 2014 卡托维兹"},
    {"id": 60, "name": "iBUYPOWER (全息) | 2014 卡托维兹"},
    {"id": 68, "name": "Reason Gaming (全息) | 2014 卡托维兹"},
    {"id": 80, "name": "Vox Eminor (全息) | 2014 卡托维兹"},
    {"id": 54, "name": "Team Dignitas (全息) | 2014 卡托维兹"},
    {"id": 62, "name": "Team LDLC.com (全息) | 2014 卡托维兹"},
    {"id": 64, "name": "Natus Vincere (全息) | 2014 卡托维兹"},
    {"id": 73, "name": "皇冠 (闪亮) | Crown (Foil)"},
    {"id": 49, "name": "咆哮黎明 | Howling Dawn"},
    {"id": 70, "name": "Team Dignitas | 2014 科隆 (全息)"},
]

POPULAR_CHARMS: list[dict[str, Any]] = [
    {"id": 1, "name": "小艾娃 | Lil' Ava"},
    {"id": 5, "name": "半宝石小刀 | Semi-Precious"},
    {"id": 10, "name": "炽热咆哮 | Hot Howl"},
    {"id": 12, "name": "合金 AK | Die-cast AK"},
    {"id": 15, "name": "黄金小人 | Baby Karat T"},
    {"id": 16, "name": "黄金反恐 | Baby Karat CT"},
    {"id": 22, "name": "小 SAS | Lil' SAS"},
]


def _normalize_skin(item: dict[str, Any]) -> dict[str, Any]:
    wid = item.get("weapon_id", "")
    w = WEAPON_BY_ID.get(wid, {})
    return {
        "id": item.get("id") or f"{wid}_{item.get('paint_index', 0)}",
        "weapon_id": wid,
        "defindex": item.get("defindex") or w.get("defindex", 0),
        "weapon_name": item.get("weapon_name") or w.get("name", wid),
        "cat": item.get("cat") or w.get("cat", "rifles"),
        "name": item.get("name", "Unknown"),
        "paint_index": int(item.get("paint_index", 0)),
        "min_float": float(item.get("min_float", 0.0)),
        "max_float": float(item.get("max_float", 1.0)),
        "rarity_name": item.get("rarity_name", "隐秘"),
        "rarity_color": item.get("rarity_color", "#eb4b4b"),
        "image": item.get("image", ""),
    }


def load_catalog() -> dict[str, Any]:
    if CACHE_FILE.exists():
        try:
            data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list) and len(data) > 50:
                return {
                    "source": "online_cache",
                    "count": len(data),
                    "weapons": WEAPONS,
                    "skins": data,
                    "seed_presets": SEED_PRESETS,
                    "popular_stickers": POPULAR_STICKERS,
                    "popular_charms": POPULAR_CHARMS,
                }
        except Exception:
            pass

    builtin = [_normalize_skin(s) for s in BUILTIN_SKINS]
    return {
        "source": "builtin",
        "count": len(builtin),
        "weapons": WEAPONS,
        "skins": builtin,
        "seed_presets": SEED_PRESETS,
        "popular_stickers": POPULAR_STICKERS,
        "popular_charms": POPULAR_CHARMS,
    }


def _map_api_category(cat_id: str, weapon_id: str) -> str:
    if weapon_id in WEAPON_BY_ID:
        return WEAPON_BY_ID[weapon_id]["cat"]
    low = (cat_id or "").lower()
    if "knife" in low or "knives" in low:
        return "knives"
    if "glove" in low:
        return "gloves"
    if "pistol" in low:
        return "pistols"
    if "smg" in low:
        return "smgs"
    if "heavy" in low or "shotgun" in low or "machinegun" in low:
        return "heavy"
    return "rifles"


def sync_online_catalog(timeout: int = 20) -> dict[str, Any]:
    """Download the complete official CS2 Chinese skins catalog (2000+ skins) and cache locally."""
    raw_items: list[dict[str, Any]] | None = None
    last_err = ""

    for url in ONLINE_API_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CS2-HLAE-Workbench/2.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw_items = json.loads(resp.read().decode("utf-8"))
                if isinstance(raw_items, list) and len(raw_items) > 100:
                    break
        except Exception as exc:
            last_err = str(exc)

    if not raw_items:
        raise RuntimeError(f"无法在线同步全量皮肤库，请检查网络或代理设置。({last_err})")

    normalized: list[dict[str, Any]] = []
    for s in raw_items:
        w = s.get("weapon") or {}
        wid = str(w.get("id") or "")
        paint_raw = s.get("paint_index")
        if paint_raw is None or str(paint_raw).strip() == "":
            continue
        try:
            paint_idx = int(paint_raw)
        except ValueError:
            continue

        cat_obj = s.get("category") or {}
        rarity_obj = s.get("rarity") or {}
        w_meta = WEAPON_BY_ID.get(wid, {})
        defindex = int(w.get("weapon_id") or w_meta.get("defindex", 0))
        cat = _map_api_category(str(cat_obj.get("id") or ""), wid)

        full_name = str(s.get("name") or "")
        short_name = full_name.split("|", 1)[1].strip() if "|" in full_name else full_name

        normalized.append(
            {
                "id": str(s.get("id") or f"{wid}_{paint_idx}"),
                "weapon_id": wid,
                "defindex": defindex,
                "weapon_name": str(w.get("name") or w_meta.get("name") or wid),
                "cat": cat,
                "name": short_name,
                "paint_index": paint_idx,
                "min_float": float(s.get("min_float") if s.get("min_float") is not None else 0.0),
                "max_float": float(s.get("max_float") if s.get("max_float") is not None else 1.0),
                "rarity_name": str(rarity_obj.get("name") or "隐秘"),
                "rarity_color": str(rarity_obj.get("color") or "#eb4b4b"),
                "image": str(s.get("image") or ""),
            }
        )

    PRESETS_SKINS_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(normalized, ensure_ascii=False), encoding="utf-8")

    return {
        "ok": True,
        "source": "online_cache",
        "count": len(normalized),
        "cache_file": str(CACHE_FILE),
    }


def export_loadout(loadout: dict[str, Any], extra_export_path: str = "", cs2_dir: str = "") -> dict[str, Any]:
    """Export current skin loadout (wear, seed, paint_index, stattrak, nametag) to JSON + CFG."""
    PRESETS_SKINS_DIR.mkdir(parents=True, exist_ok=True)

    items = []
    cfg_lines = [
        "// CS2 HLAE Workbench — 换肤配装导出 (!gen / PaintKit 速查)",
        "// 格式: !gen <defindex> <paint_index> <seed> <wear>",
        "",
    ]

    for key, entry in loadout.items():
        if not isinstance(entry, dict):
            continue
        defindex = int(entry.get("defindex", 0))
        paint_index = int(entry.get("paint_index", 0))
        seed = int(entry.get("seed", 0))
        wear = float(entry.get("wear", 0.001))
        stattrak = bool(entry.get("stattrak", False))
        stattrak_count = int(entry.get("stattrak_count", 0))
        nametag = str(entry.get("nametag", "")).strip()
        team = str(entry.get("team", "both"))
        weapon_name = str(entry.get("weapon_name", key))
        skin_name = str(entry.get("skin_name", ""))

        gen_cmd = f"!gen {defindex} {paint_index} {seed} {wear:.6f}"
        item_obj = {
            "slot_key": key,
            "weapon_id": entry.get("weapon_id", key),
            "weapon_name": weapon_name,
            "defindex": defindex,
            "skin_name": skin_name,
            "paint_index": paint_index,
            "wear": round(wear, 6),
            "seed": seed,
            "stattrak": stattrak,
            "stattrak_count": stattrak_count,
            "nametag": nametag,
            "team": team,
            "gen_cmd": gen_cmd,
        }
        items.append(item_obj)
        cfg_lines.append(f"// {weapon_name} | {skin_name} (磨损 {wear:.6f}, 模板 #{seed})")
        cfg_lines.append(f'echo "{gen_cmd}"')

    payload = {
        "version": 2,
        "count": len(items),
        "items": items,
    }
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)
    LOADOUT_JSON_FILE.write_text(json_text, encoding="utf-8")
    LOADOUT_CFG_FILE.write_text("\n".join(cfg_lines) + "\n", encoding="utf-8")

    synced_paths = [str(LOADOUT_JSON_FILE), str(LOADOUT_CFG_FILE)]

    if extra_export_path.strip():
        target = Path(extra_export_path.strip())
        if target.is_dir():
            target = target / "skins_loadout.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json_text, encoding="utf-8")
        synced_paths.append(str(target))

    if cs2_dir.strip():
        cs2_cfg = Path(cs2_dir.strip()) / "game" / "csgo" / "cfg"
        if cs2_cfg.exists():
            dst = cs2_cfg / "skins_gen.cfg"
            dst.write_text("\n".join(cfg_lines) + "\n", encoding="utf-8")
            synced_paths.append(str(dst))

    return {
        "ok": True,
        "count": len(items),
        "synced_paths": synced_paths,
        "payload": payload,
    }
