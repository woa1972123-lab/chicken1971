import base64, html, io, json, re, pathlib, shutil, urllib.request
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from PIL import Image
from xml.sax.saxutils import escape

root=pathlib.Path('.')
out=root/'public'
out.mkdir(exist_ok=True)
source=(root/'index.html').read_text(encoding='utf-8')
(out/'index.html').write_text(source,encoding='utf-8')
pages=json.loads((root/'proposal_pages.json').read_text(encoding='utf-8'))
assert len(pages)==20
images=[]
for data in re.findall(r'data:image/[^;]+;base64,([A-Za-z0-9+/=]+)',source):
    im=Image.open(io.BytesIO(base64.b64decode(data))).convert('RGB')
    images.append(im)
assert len(images)>=6
font='HYGothic-Medium'
try:
    url='https://raw.githubusercontent.com/google/fonts/main/ofl/nanumgothic/NanumGothic-Regular.ttf'
    with urllib.request.urlopen(url,timeout=20) as r: pathlib.Path('/tmp/ch1971-nanum.ttf').write_bytes(r.read())
    pdfmetrics.registerFont(TTFont('Nanum','/tmp/ch1971-nanum.ttf'))
    font='Nanum'
except Exception:
    pdfmetrics.registerFont(UnicodeCIDFont(font))
W,H=A4
yellow=HexColor('#F5CE56'); black=HexColor('#202020'); gray=HexColor('#626262'); cream=HexColor('#FFF4DE')
c=canvas.Canvas(str(out/'proposal.pdf'),pagesize=A4)
c.setTitle('CHICKEN 1971 - 20-page franchise proposal')
c.setAuthor('CHICKEN 1971')
M=42
def line(text,x,y,size=11,color=black):
    c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,text)
def pic(im,y,maxh=275):
    iw,ih=im.size
    scale=min((W-2*M)/iw,maxh/ih)
    w,h=iw*scale,ih*scale
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=87);buf.seek(0)
    c.drawImage(ImageReader(buf),(W-w)/2,y-h,w,h)
    return y-h-12
def body(lines,y):
    blocks=[s.strip().replace('F&S;','F&S') for s in lines if s.strip()]
    for size in [12,11,10,9,8]:
        style=ParagraphStyle('p',fontName=font,fontSize=size,leading=size*1.45,wordWrap='CJK',textColor=black)
        ps=[Paragraph(escape(s),style) for s in blocks]
        hh=[p.wrap(W-2*M,900)[1] for p in ps]
        gap=5 if size>=11 else 3
        if sum(hh)+len(ps)*gap<y-54:break
    for p,h in zip(ps,hh):
        y-=h;p.drawOn(c,M,y);y-=gap
    assert y>=45, ('overflow',y)
def footer(i):
    c.setStrokeColor(yellow);c.line(M,43,W-M,43)
    line('사업기획 초안 | AI 콘셉트 이미지 | 가맹 문의 1551-3827',M,28,8,gray)
    c.setFont(font,8);c.drawRightString(W-M,28,f'{i:02d} / 20')
# Reconstructed public edition, not identical original typesetting.
for i,p in enumerate(pages,1):
    rows=[s.strip() for s in p.splitlines() if s.strip()]
    if i==1:
        c.setFillColor(yellow);c.rect(0,0,W,H,fill=1,stroke=0)
        line('FRANCHISE BUSINESS PROPOSAL / 20P',M,H-45,12)
        c.setFont('Helvetica-BoldOblique',52);c.setFillColor(black);c.drawString(M,H-110,'CHICKEN')
        c.setFont('Helvetica-BoldOblique',112);c.drawString(M,H-218,'1971')
        line('서민의 한 끼, 가격의 거품을 빼다.',M,H-255,19)
        y=pic(images[0],H-277,250)
        line('서민통닭 8,900원  |  서민삼계탕 9,900원',M,y-12,21)
        line('1,100평 육가공 제조공장 기반',M,y-45,14)
        line('제조원: 주식회사 한터 F&S',M,y-68,12)
        line('판매원: 주식회사 파란홀딩스',M,y-88,12)
        line('전국 가맹 상담 1551-3827',M,y-110,16)
        line('공개용 재편집본 · AI 콘셉트 이미지 · 사업기획 초안',M,25,9)
    else:
        c.setFillColor(yellow);c.rect(0,H-28,W,28,fill=1,stroke=0)
        line('CHICKEN 1971 / '+rows[0],M,H-19,10)
        line(rows[1],M,H-65,23)
        y=H-83
        mapping={2:0,5:1,6:1,7:1,8:0,10:3,11:3,12:4,13:5,14:5,19:0}
        if i in mapping:
            # Shorter image on content-heavy pages; preserve complete extracted text.
            y=pic(images[mapping[i]],y,250 if len(rows)<23 else 190)
        if i==3:
            for j,col in enumerate(['#F5CE56','#202020','#FFF4DE','#E83B28']):
                c.setFillColor(HexColor(col));c.rect(M+j*128,y-45,116,38,fill=1,stroke=0)
            y-=60
        body(rows[2:],y)
        footer(i)
    c.showPage()
c.save()
assert (out/'proposal.pdf').stat().st_size>10000
print('Built CHICKEN 1971 public site and 20-page PDF')
