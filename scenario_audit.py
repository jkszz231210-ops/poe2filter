"""Synthetic first-match fixtures, not a game emulator."""
import shlex, operator

OPS={'=':operator.eq,'==':operator.eq,'>=':operator.ge,'<=':operator.le,'>':operator.gt,'<':operator.lt,'!=':operator.ne}


NUM={'AreaLevel','ItemLevel','GemLevel','WaystoneTier','Quality','Sockets','StackSize','UnidentifiedItemTier','Width','Height','BaseEnergyShield','BaseArmour','BaseEvasion'}


BOOL={'Corrupted','Mirrored','Identified','TwiceCorrupted','AnyEnchantment','AlwaysShow','HasVaalUniqueMod','IsVaalUnique'}


def condition(line,item):
 k,*args=shlex.split(line);k=k.lower();op=args.pop(0) if args and args[0] in OPS else '='
 if k=='continue':return True
 if k in ('class','basetype'):
  a=item.get(k,'').casefold();return any(a==v.casefold() if op=='==' else v.casefold() in a for v in args)
 if k=='rarity':return item.get(k,'Normal').lower() in [v.lower() for v in args]
 if k in {n.lower() for n in NUM}:return OPS[op](item.get(k,0),int(args[0]))
 if k in {n.lower() for n in BOOL}:return item.get(k,False)==(args[0].lower()=='true')
 if k=='hasexplicitmod':
  # Synthetic fixture has no explicit mods. Only use for unmodified examples.
  return False
 raise ValueError(line)


def match(rows,item):
 for r in rows:
  if all(condition(c,item) for c in r['cond']) and not r['continue']:return r
 raise ValueError('no match')


def item(cls,base,**kw):return {'class':cls,'basetype':base,'arealevel':82,'itemlevel':82,'stacksize':1,**kw}

