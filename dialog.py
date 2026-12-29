import re
from engine import canonical

INTRO = re.compile(r"^(?:(?:ВФЫВ|ой|ФЫВк|ды|дываывавыаа|неавыат|нафываверное|моимсисмжет быть|маму|я мамадумаю|чтмамао|вомамаобще|по момамаему|если чесмаматно|вмамароде|скормамаее всемамаго|я счимаматаю) )+")
def repeated(text, previous):
    def words(value):
        return [w for w in INTRO.sub("",canonical(value)).split() if w not in {"и","же","всё-таки"}]
    a,b=words(text),words(previous)
    if not a or not b:
        return canonical(text)==canonical(previous)
    if a==b or (len(a)>=2 and len(b)>=2 and a[-2:]==b[-2:] and len(a[-1])>=4):
        return True
    content=lambda words:{w for w in words if len(w)>3}
    x,y=content(a),content(b)
    return len(x & y)>=2 and len(x & y)/len(x | y)>=0.65

def acceptable(text,history,message):
    key=canonical(text)
    if not key or re.search(r"[<>\u3400-\u9fff\ufffd]|(.{5,}?)\1{2,}|(?:\d\D*){5}",text):
        return False
    if key in {"дМНОГО","10"} and "сколько" not in message.lower():
        return False
    if key==canonical(message) and key not in {"ХУЙ","МАМА","НУТИК","МАМААААААААААААААААААААААААААААААА"}:
        return False
    return not any(repeated(text,a) for _,a in history)

