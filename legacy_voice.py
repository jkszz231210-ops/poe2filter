"""Upstream text parsing, extracted unchanged from dev.29."""
import re

HEADER = re.compile(r'^\s*(Show|Hide|Minimal)\b(?:\s|#|$)',re.I)


def active(line): return line.split('#',1)[0].strip()


def readtext(data): return data.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')


def blocks(text):
    pre=[]; chunks=[]; current=None
    for ln in text.splitlines():
        if HEADER.match(ln):
            if current is not None: chunks.append(current)
            current=[ln]
        elif current is not None: current.append(ln)
        else: pre.append(ln)
    if current is not None: chunks.append(current)
    return pre,chunks

