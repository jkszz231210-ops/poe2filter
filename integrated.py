"""RC4 sound path and volume contract; no audio assets."""

DIR='Whisper_RC4'


VOLUME={'M':240,'X':215,'S':185,'P':145,'A':115,'B':80,'C':55,'D':35,'Q':105,'U':145}


IDS={'M':7,'X':5,'S':6,'P':4,'A':1,'B':2,'C':9,'D':10,'Q':3,'U':8}


SOUND={'PlayAlertSound','PlayAlertSoundPositional','CustomAlertSound','CustomAlertSoundOptional'}


def path(g,c):return f'{DIR}/{g}_{c}.mp3'

