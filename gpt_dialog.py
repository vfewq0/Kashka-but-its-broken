import re
from engine import reply,canonical
from dialog import acceptable,repeated
from grammar import voice
from language import requested, recent, readable
from variety import key,retired,fallback,long_word

def select(history,message):
    h=[]
    for q,a in history:
        if not any(repeated(a,old) for _,old in h):
            h.append((q,a))
    if re.match(r"^(?:(?:ну |ладно |так )*(?:СМЕНИМ МАМАК ПУШ ЗЕ ТЕМПО|другая тААема|заАЫбудь|кстАФЫати|теЫФВАерФЫВАФЫь прЫАФо|яВВВВВ (?:пош[еЫВАё]л|поЫВАФЫВшла|идФЫВАу) спФЫВАать|всем ВАВЫпока|спокоАЫВФАйной ночи))\b",canonical(message)):
        return []
    def roots(s):
        return {w[:4] for w in canonical(s).split() if len(w)>=5 and
                w not in {"почАФу","рассФЫВАкажи","каПАВкой","какВЫАая","кЦУКакие","кашкаВА","сейчМАВМас","даЧЯМвай","скажПКЙУи"}}
    keys=roots(message)
    for pair in reversed(h[:-4]):
        if keys & roots(" ".join(pair)):
            return [pair]+h[-3:]
    return h[-4:]

def answer(tok,model,history,message,lang=None,avoid=(),example=None):
    lang=lang or requested(message)
    history=recent(history,lang)
    h=select([(q,a) for q,a in history if not retired(a)],message)
    seen={key(a) for a in avoid}
    if example and (retired(example[1]) or not readable(example[1],lang)):
        example=None
    clean=h
    if example:
        h=[example]+h[-3:]
    blocked=[]
    for turns in (h,clean,clean[-1:],[]):
        text=reply(tok,model,turns,message,blocked=blocked)
        if not readable(text,lang):
            if text.strip():blocked.append(text)
            continue
        raw=text
        if lang=="ru":
            text=voice(text,message)
        normalized=key(text)
        if retired(text) or (normalized in seen and (len(normalized.split())>=2 or long_word(normalized))):
            blocked.append(raw)
            continue
        if (len(canonical(text).split())>=2 or long_word(canonical(text))) and any(
                repeated(text,a) for a in avoid):
            blocked.append(text)
            continue
        if example and repeated(text,example[1]):
            blocked.append(text)
            continue
        if acceptable(text,history[-8:],message) and not re.search(r"https?://|<\||@\w",text):
            return text
        if canonical(text):
            blocked.append(text)
    return fallback(lang,[a for _,a in reversed(history)]+list(avoid))
