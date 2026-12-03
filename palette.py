"""Whisper color design tokens. sRGB only; sizes/sounds/effects remain stage-owned.
Each entry is (text, border, background). All named themes share semantic roles.
"""
from __future__ import annotations
import re

THEMES={
    'celadon': { # default: warm-metal / cool mineral / restrained garnet
        'M':('281B33','E9BB5D','FFF0C7'),
        'X':('112D30','D8F6E7','80E0C8'),
        'S':('431E29','F7D3AB','F1A99F'),
        'A':('F8D79C','B68E58','342522'),
        'B':('C3DDF0','6789A3','202F40'),
        'C':('CBD9CB','63776F','232E2C'),
        'D':('B4BBC1','46515A','20262C'),
        'P':('C4F3EA','C7A26A','34304D'),
        'Q':('D6F5CD','78B293','193A2B'),
        'U':('FAD9F1','DA92C0','49243F'),
    },
    'nocturne': { # pearl / iris / amber, dark plum accents
        'M':('26213A','D7B57B','FFF0D4'),
        'X':('2A1B43','EBE1FF','C8B7F3'),
        'S':('342510','FFEBB5','E9B96E'),
        'A':('F5C6BD','A67479','39252D'),
        'B':('B7ECE8','559998','153236'),
        'C':('CAD5E4','687C96','252E3C'),
        'D':('B5BCC4','49545C','22272D'),
        'P':('D7E4FF','C4A773','303858'),
        'Q':('DAF3CE','7EBA8D','1E382D'),
        'U':('FFDBEC','D998B4','4D253A'),
    },
    'ember': { # ice porcelain / saffron / vermilion, editorial high contrast
        'M':('14283B','C9B177','F4F4E9'),
        'X':('35230F','FFE9B3','F3C563'),
        'S':('3C1E25','FAD5CA','F09C96'),
        'A':('CEEEE8','73B5AA','203A3A'),
        'B':('D8D6F4','8178A6','2F2D43'),
        'C':('D8D4C8','7B7465','302D28'),
        'D':('B8BEC0','50575B','23282A'),
        'P':('F5E0BA','77B4BD','213A49'),
        'Q':('D9F4D0','79B194','1E382D'),
        'U':('F8D6EE','DA92BA','4B2742'),
    },
}
# Approved white reward family, RGB tuples are text / border / background.
THEMES['red_electric']={
    'M':('805000','D89B00','FFFFFF'), # dark gold ink; bright metallic frame
    'X':('7100BF','A000FF','FFFFFF'), # violet, distinct from red
    'S':('FF0000','FF0000','FFFFFF'), # canonical Divine signal, intentional contrast exception
    'P':('0052B8','0052B8','FFFFFF'), # protected potential, not confirmed market value
    'A':('FFB660','AA5535','251715'),
    'B':('BBE2FF','527EB0','142330'),
    'C':('B7C9C7','40545C','141B20'),
    'D':('A3A8AF','343940','15181C'),
    'Q':('D3F6C0','72B868','15301E'),
    'U':('FFDFFD','FA77DB','401033'),
}
DEFAULT='red_electric' 
NAMES={'celadon':'曜金 · 冷玉','nocturne':'夜幕 · 鸢尾','ember':'白瓷 · 朱砂','red_electric':'赤电 · 白底奖励'}
# Known inherited accent RGBs only. Preserve alpha and whether a directive exists;
# do not change default rarity colors, rule conditions, or Continue semantics.
LEGACY={
 (0,240,190):'87CDBB',(20,240,240):'9EDDE7',
 (0,255,255):'A5DFE8',(125,255,89):'B5D88A',
 (255,255,0):'F2DC95',(220,220,0):'D2BC76',
 (220,50,0):'D88C72',(240,0,0):'E88D85',
 (250,0,0):'EA9691',(255,0,0):'E48A84',
 (220,0,255):'C3A1E2',(255,0,255):'D49BCB',
 (180,75,225):'BA9BDC',(200,75,200):'C492C1',
 (0,70,255):'7C9CD5',(136,136,255):'A6A7DC',
 (74,230,58):'96D69B',(0,200,95):'71C59D',
 (20,20,0):'202623',(40,40,0):'34322A',
 (10,0,40):'24253B',(6,0,60):'252D43',
 (47,0,74):'392B49',(0,50,0):'253A2C',
 (53,13,13):'3D2527',(65,0,0):'4A282E',
 (255,127,127):'DBA19C',(245,175,0):'DCB773',
 (20,140,60):'63977B',
}
COLOR_KEYS={'SetTextColor','SetBorderColor','SetBackgroundColor'}

def rgb(h):return tuple(int(h[i:i+2],16) for i in (0,2,4))

def apply(style, theme=DEFAULT):
    return {tier:(s[0],*(rgb(c) for c in THEMES[theme][tier]),*s[4:]) for tier,s in style.items()}

def heritage(line):
    # Match directives, not comments. Keep indentation, explicit alpha and comment.
    m=re.match(r'^(\s*Set(?:Text|Border|Background)Color\s+)(\d+)\s+(\d+)\s+(\d+)(?=\s|$)(.*)$',line)
    if not m:return line
    h=LEGACY.get(tuple(int(m[i]) for i in (2,3,4)))
    return m[1]+' '.join(map(str,rgb(h)))+m[5] if h else line

def lum(c):
    return sum(w*(v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v,w in zip(c,(.2126,.7152,.0722)))

def contrast(a,b):
    x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)


def min_contrast(theme,tier):
    # Pure red on white is 3.998:1. Keep the approved canonical large-label signal;
    # do not misrepresent it as meeting the 4.5:1 normal-text target.
    return 3.9 if theme=='red_electric' and tier=='S' else (6.5 if theme=='red_electric' else 7)
