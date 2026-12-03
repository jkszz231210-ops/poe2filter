"""Preleague compatibility helpers from dev.29; no economic overlays."""
import re
from pathlib import Path
import legacy_voice as old
import palette

ROOT=Path(__file__).resolve().parent


STAGES=[('01','剧情开荒',0),('02','剧情后期',1),('03','异界起步',2),('04','异界成型',3),('05','高阶刷图',4),('06','高收益速刷',5),('07','极限速刷',6)]


STYLE={
 'M':(45, (255, 239, 174), (255, 213, 75), (48, 12, 92), 7, 150, 'Purple', '0 Purple Star'),
 'X':(45, (36, 6, 31), (255, 239, 151), (255, 102, 203), 5, 150, 'Pink', '0 Pink Diamond'),
 'S':(44, (115, 8, 28), (255, 40, 73), (255, 252, 238), 6, 150, 'Red', '0 Red Star'),
 'A':(40, (27, 16, 5), (255, 216, 114), (250, 169, 44), 1, 120, 'Orange', '0 Orange Circle'),
 'B':(36, (150, 246, 255), (53, 194, 220), (8, 36, 48), 2, 85, 'Cyan Temp', '1 Cyan Diamond'),
 'C':(31, (199, 215, 170), (85, 108, 69), (25, 34, 25), None, 0, None, '2 Green Circle'),
 'D':(25, (169, 177, 178), (62, 72, 76), (23, 28, 31), None, 0, None, None),
 'P':(42, (255, 237, 133), (114, 165, 255), (26, 49, 111), 4, 110, 'Blue', '0 Blue Diamond'),
 'Q':(42, (205, 255, 215), (90, 221, 135), (15, 58, 39), 3, 110, 'Green', '0 Green Pentagon'),
 'U':(45, (255, 223, 253), (250, 119, 219), (64, 16, 51), 8, 130, 'Pink', '0 Pink Pentagon'),
}


STYLE=palette.apply(STYLE)


CAT={'currency':'通货','gems':'技能与辅助宝石','uniques':'暗金','waystones':'地图 / 途径石','waystone':'地图 / 途径石','sockets':'符文 / 灵魂核心','fragments':'碎片 / 石板','gold':'金币','questlikeexception':'任务 / 钥匙','jewels':'珠宝','relics':'圣物','leveling':'开荒装备','endgame':'异界装备','exotic':'特殊装备','exoticbases':'特殊基底','exoticmods':'特殊词缀','ut':'未鉴定装备','rr':'稀有装备','rare':'稀有装备','decorators':'装饰规则','maplike':'特殊地图','miscmapitemsextra':'地图机制','anyremaining':'未知兜底','hidelayer':'隐藏层','chancing':'机会石基底','artifact':'特殊物品','verisium':'赛季机制','xenotiering':'装备分级','special':'保护规则'}


SUB={'essence':'精华','omen':'预兆','emotions':'情绪类通货','catalysts':'催化剂','splinter':'裂片','lineage':'族裔宝石','uncut':'未切割宝石'}


VIS={'SetFontSize','SetTextColor','SetBorderColor','SetBackgroundColor','PlayAlertSound','PlayAlertSoundPositional','PlayEffect','MinimapIcon','CustomAlertSound','CustomAlertSoundOptional','DisableDropSound','EnableDropSound'}


def active(b):return [old.active(l) for l in b if old.active(l)]


def key(l):return l.split()[0] if l.split() else ''


def typ(h):
 m=re.search(r'\$type->(\S+)',h);return m.group(1) if m else 'other'


def cat(h):
 t=typ(h).split('->');return SUB.get(t[1],CAT.get(t[0],'其他规则')) if len(t)>1 else CAT.get(t[0],'其他规则')


def style_lines(t,voice=None):
 f,tx,br,bg,s,v,beam,icon=STYLE[t];out=[f'SetFontSize {f}']
 for k,c in [('SetTextColor',tx),('SetBorderColor',br),('SetBackgroundColor',bg)]:out.append(k+' '+' '.join(map(str,(*c,255))))
 if s:out.append(f'CustomAlertSound "PW_{voice}.mp3" {v}' if voice else f'PlayAlertSound {s} {v}')
 if beam:out.append('PlayEffect '+beam)
 if icon:out.append('MinimapIcon '+icon)
 return out


def block(h,conds,t,voice=None):
 return [('Hide' if t=='H' else 'Show')+' # '+h,*['\t'+l for l in conds+([] if t=='H' else style_lines(t,voice))],'']


def source(z,level,mode='DARKMODE'):
 ns=[n for n in z.namelist() if f'/(STYLE) {mode}/' in n and re.search(rf' - {level}-',n) and n.endswith('.filter')];assert len(ns)==1,ns
 return old.readtext(z.read(ns[0]))


def rows(text):
 _,bs=old.blocks(text); rr=[]
 for idx,b in enumerate(bs,1):
  a=active(b); props={key(l):l.split()[1:] for l in a[1:] if key(l) in VIS}; cond=[l for l in a[1:] if key(l) not in VIS]; names=[n for l in cond if l.startswith('BaseType ') for n in re.findall(r'"([^\"]+)"',l)]
  rr.append({'id':idx,'kind':a[0].split()[0],'header':b[0],'cat':cat(b[0]),'names':names,'exact':any(l.startswith('BaseType == ') for l in cond),'cond':cond,'props':props,'continue':'Continue' in cond})
 return rr

