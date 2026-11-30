from pathlib import Path
import base64, io, re, html, os
from html.parser import HTMLParser
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from PIL import Image
from xml.sax.saxutils import escape

root=Path('.')
out=root/'public'/'chimac2027'
out.mkdir(parents=True,exist_ok=True)
s=(root/'chimac2027-kpop/site/index.html').read_text(encoding='utf-8')
pairs=[
 ('일산 킨텍스(KINTEX)','송도달빛축제공원'),
 ('일산 킨텍스','송도달빛축제공원'),
 ('대관·전시장·배치·수용인원','공원 사용 승인·행사 구역·배치·수용인원'),
 ('킨텍스 공간 구성과 관람객 동선','송도달빛축제공원 공간 구성과 관람객 동선'),
 ('킨텍스 시설 협의','공원 시설 및 야외 운영 협의'),
 ('사용 전시장 및 실내외 공간, 조리·주류 제공 허용 여부, 전력·급배수·소방·음향·폐기물 처리와 비상 대피 협의.','공원 사용 구역과 임시 무대·텐트, 조리·주류 제공 허용 여부, 임시 전력·급배수·소방·음향·폐기물 처리 및 비상 대피로 협의. 우천·강풍 시 운영 중단 기준 마련.'),
 ('킨텍스 대관 및 전시장 협의','송도달빛축제공원 사용 승인 및 행사 구역 협의'),
 ('킨텍스 대관·협찬','공원 사용 승인·협찬'),
 ('대관 및 세부 전시장 확정 공지','공원 사용 승인 및 행사 구역 확정 공지'),
 ('킨텍스 대관 및 세부 전시장','공원 사용 승인 및 행사 구역'),
 ('기상 대응, 안전인력','우천·강풍 대응 및 야외 임시시설 안전, 안전인력'),
 ('마지막 입장·배식 종료 시간과 우천 대응 사전 안내.','마지막 입장·배식 종료 시간과 우천·강풍·행사 중단 기준 사전 안내.'),
 ('입장권 정책, 무제한 식음료, EDM 메인 프로그램 및 K-POP 아이돌 공연, 일정, 공간·안전 운영, 스폰서 및 재원 계획을 담은 12페이지 PDF입니다.','송도달빛축제공원 개최 예정으로 수정한 12페이지 기획안입니다. 입장권·무제한 식음료·EDM 및 K-POP 공연·일정·공간·안전·재원 계획을 담았습니다.')
]
for a,b in pairs:s=s.replace(a,b)
benefit='치맥난장 2027의 모든 수익금은 사단법인 한국신체장애인복지회를 통해 장애인 복지지원과 창업지원에 전액 지원됩니다.'
s=s.replace('<nav><a href="#ticket">','<nav><a href="#benefit">공익사업</a><a href="#ticket">',1)
s=s.replace('<a class="btn" href="#ticket">입장권 안내</a>','<a class="btn" href="#ticket">입장권 안내</a><div style="margin-top:18px;background:#171717;color:#ffd32a;border-radius:8px;padding:15px 18px;font-weight:850">수익금 100% 공익 지원<br><span style="font-size:14px;color:#fff">'+benefit+'</span></div>',1)
s=s.replace('<section class="section dark" id="program">','<section class="section" id="benefit"><div class="wrap"><div class="eyebrow">SOCIAL IMPACT / 100%</div><h2>함께 즐기는 축제, 함께 만드는 내일</h2><p class="notice"><strong>'+benefit+'</strong></p><div class="cards"><article class="card"><h3>장애인 복지지원</h3><p>장애인의 복지 증진과 자립을 위한 지원.</p></article><article class="card"><h3>장애인 창업지원</h3><p>장애인의 경제적 자립과 창업 기회를 위한 지원.</p></article><article class="card"><h3>수익금 전액 지원</h3><p>행사 수익금 전액을 사단법인 한국신체장애인복지회를 통해 지원하는 공익 행사입니다. 세부 정산 및 지원 방식은 주최 측과 협의 후 확정합니다.</p></article></div></div></section><section class="section dark" id="program">',1)
s=s.replace('<p>2027년 4월 2일~4일 · 송도달빛축제공원 개최 예정</p>','<p>'+benefit+'</p><p>2027년 4월 2일~4일 · 송도달빛축제공원 개최 예정</p>',1)
assert s.count(benefit)>=3
assert not re.search(r'킨텍스|KINTEX|전시장|일산',s,re.I)
(out/'index.html').write_text(s,encoding='utf-8')
# Use the existing sponsor concept images, not invented venue photographs.
images=[]
for b64 in re.findall(r'data:image/[^;]+;base64,([A-Za-z0-9+/=]+)',s):
    with Image.open(io.BytesIO(base64.b64decode(b64))) as im:
        images.append(im.convert('RGB'))
assert len(images)>=3
class Sections(HTMLParser):
    def __init__(self):
        super().__init__();self.sections={};self.sec=None;self.field=None;self.parts=[];self.current=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=='section' and d.get('id'):
            self.sec=d['id'];self.sections[self.sec]={'title':'','intro':'','cards':[]}
        if self.sec and tag=='article':self.current=['','']
        if self.sec and tag in ('h2','h3','p'):
            self.field=tag;self.parts=[]
    def handle_data(self,data):
        if self.field:self.parts.append(data)
    def handle_endtag(self,tag):
        if tag==self.field and self.sec:
            t=''.join(self.parts).strip();v=self.sections[self.sec]
            if tag=='h2':v['title']=t
            elif tag=='h3' and self.current is not None:self.current[0]=t
            elif tag=='p':
                if self.current is not None:self.current[1]=t
                elif not v['intro']:v['intro']=t
            self.field=None
        if tag=='article' and self.sec and self.current is not None:
            self.sections[self.sec]['cards'].append(self.current);self.current=None
        if tag=='section':self.sec=None;self.field=None
parser=Sections();parser.feed(s)
v=parser.sections
def section(id,label,img=None):
    x=v[id];return (label,x['title'],x['intro'],x['cards'],img)
pages=[
 ('01 / OVERVIEW','입장권 하나로 즐기는 치맥난장','EDM을 메인 프로그램으로, K-POP 아이돌 초청 공연과 치맥을 함께 즐기는 3일간의 축제.',[
 ('핵심 가격','입장권 10,000원. 행사장 내 제공되는 치킨과 모든 식음료를 별도 결제 없이 무제한 이용하는 기획.'),
 ('행사 일정','2027년 4월 2일(금) ~ 4월 4일(일), 총 3일. 송도달빛축제공원 개최 예정. 공원 사용 승인 및 행사 구역 확정 후 공지.'),
 ('축제 방향','대구 치맥축제의 대규모 먹거리·공연 분위기를 참고하되, 치맥난장만의 정액 입장 모델을 적용.'),
 ('공익적 가치 및 수익금 사용',benefit+' 장애인과 비장애인이 함께 즐기는 포용형 행사.')],None),
 section('ticket','02 / TICKET'),
 ('03 / BRAND','치맥 × EDM × K-POP','옐로우·블랙의 MZ 스트리트와 EDM 무대의 강렬한 에너지를 결합.',[
 ('메인 메시지','입장료 만원! 치맥 무제한, EDM과 K-POP 아이돌 공연까지!'),
 ('비주얼','대형 LED, 사운드 웨이브 그래픽, 옐로우·블랙과 네온 포인트. 무대·입구·팔찌·부스·안내물 통일.'),
 ('관람객 경험','치맥존과 공연존을 오가며 여유롭게 체류. 가족·청년·지역 주민이 함께 이용할 수 있는 공간.'),
 ('브랜드 확장','치맥난장 자체의 축제 정체성을 확보하고 치킨1971을 메인 스폰서로 명확히 구분.')],1),
 section('section3','04 / FOOD',0),section('program','05 / PROGRAM'),section('schedule','06 / SCHEDULE'),section('section6','07 / VENUE'),
 ('08 / FINANCE','재원 설계 및 수익금 전액 지원',benefit,[
 ('입장권 매출 시나리오','유료 입장 누계 3,000명: 3,000만원 / 10,000명: 1억원 / 30,000명: 3억원. 단순 매출 가정이며 확정 예측이 아님.'),
 ('주요 수입','입장권 수입, 메인·협찬 스폰서 후원, 체험·홍보 부스 협력 수입 등. 금액 및 계약 미확정.'),
 ('주요 지출','치킨·식사·맥주·음료 원가, 운송·냉장·배식, 공원 사용·임시시설·EDM 무대·DJ 및 아이돌 섭외·음향·조명, 안전·위생·인력·보험·홍보비.'),
 ('수익금 사용 원칙','행사 수익금 100%를 사단법인 한국신체장애인복지회를 통해 장애인 복지지원과 창업지원에 사용. 정산 기준과 세부 지원 방식은 주최 측 협의 후 확정.'),
 ('운영 판단','예매 정원과 공급능력을 함께 설정하며, 입장료 1만원 유지에 필요한 후원금·공급계약을 먼저 확보.')],None),
 section('section8','09 / SPONSOR',2),section('section9','10 / SAFETY'),section('section10','11 / EXECUTION')]
assert len(pages)==11 and all(p[3] for p in pages)
font='HYGothic-Medium';bold=font
pdfmetrics.registerFont(UnicodeCIDFont(font))
# Prefer installed Nanum fonts where available.
for p in [Path('/usr/share/fonts/truetype/nanum/NanumGothic.ttf'),Path('/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf')]:
    if p.is_file():
        n=p.stem;pdfmetrics.registerFont(TTFont(n,str(p)))
        if 'Bold' in n:bold=n
        else:font=n
if bold=='HYGothic-Medium':bold=font
W,H=A4;M=40;Y=HexColor('#FFD32A');B=HexColor('#171717');G=HexColor('#555555');P=HexColor('#F7F5ED')
c=canvas.Canvas(str(out/'proposal.pdf'),pagesize=A4)
c.setTitle('CHIMAC NANJANG 2027 - Songdo Moonlight Festival Park');c.setAuthor('PARAN HOLDINGS')
def text(t,x,y,size=12,color=B,f=None):
    c.setFillColor(color);c.setFont(f or font,size);c.drawString(x,y,t)
def para(t,x,y,width,size=12,color=B,f=None,leading=None):
    p=Paragraph(escape(t),ParagraphStyle('p',fontName=f or font,fontSize=size,leading=leading or size*1.42,wordWrap='CJK',textColor=color))
    _,h=p.wrap(width,900);p.drawOn(c,x,y-h);return y-h
def pic(im,x,y,w,h):
    iw,ih=im.size;scale=min(w/iw,h/ih);ww,hh=iw*scale,ih*scale
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=88);buf.seek(0)
    c.drawImage(ImageReader(buf),x+(w-ww)/2,y-hh,ww,hh);return y-hh
c.setFillColor(Y);c.rect(0,0,W,H,fill=1,stroke=0)
text('CHIMAC NANJANG / 2027 FESTA',M,H-42,14,B,bold)
text('치맥난장',M,H-115,52,B,bold)
text('EDM / K-POP',M,H-151,23,B,bold)
text('입장권 10,000원',M,H-197,29,B,bold)
text('치킨 · 맥주 · 모든 식음료 무제한',M,H-228,18,B,bold)
text('2027. 04. 02(금) - 04. 04(일)',M,H-254,15)
text('송도달빛축제공원 개최 예정',M,H-278,17,B,bold)
y=pic(images[0],M,H-296,W-2*M,230)
text('메인 스폰서 상품 콘셉트 이미지 / 행사 제공 규격 별도 확정',M,y-14,9,G)
y-=42
for a,b in [('주최','사단법인 한국신체장애인복지회'),('주관','소셜뉴스 링크'),('제작','주식회사 파란홀딩스'),('메인 스폰서','치킨1971')]:
    text(a,M,y,12,B,bold);text(b,M+110,y,12);y-=24
c.setFillColor(B);c.roundRect(M,53,W-2*M,68,8,fill=1,stroke=0)
para('수익금 100% 공익 지원',M+12,111,W-2*M-24,15,Y,bold,20)
para(benefit,M+12,88,W-2*M-24,10,HexColor('#FFFFFF'),font,13)
text('행사장 사용 승인·티켓 세부조건·공급계약 확정 전 기획안',M,32,10,G);c.showPage()
for i,(label,title,intro,cards,im) in enumerate(pages,2):
    c.setFillColor(P);c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(B);c.rect(0,H-30,W,30,fill=1,stroke=0)
    text('CHIMAC NANJANG 2027',M,H-20,11,Y,bold)
    text(label,M,H-64,13,G,bold)
    y=para(title,M,H-76,W-2*M,26,B,bold,31)-10
    y=para(intro,M,y,W-2*M,13,G)-18
    if im is not None:
        y=pic(images[im],M,y,W-2*M,167)-12
        text('치킨1971 브랜드 콘셉트 이미지 (실제 축제 현장 아님)',M,y,9,G);y-=16
    for t,b in cards:
        style=ParagraphStyle('measure',fontName=font,fontSize=11.5,leading=15.5,wordWrap='CJK')
        q=Paragraph(escape(b),style);_,h=q.wrap(W-2*M-34,900)
        height=h+42
        c.setFillColor(HexColor('#FFFFFF'));c.roundRect(M,y-height,W-2*M,height,8,fill=1,stroke=0)
        c.setFillColor(Y);c.rect(M,y-height,4,height,fill=1,stroke=0)
        text(t,M+16,y-21,14,B,bold)
        para(b,M+16,y-30,W-2*M-34,11.5,B,leading=15.5)
        y-=height+12
    assert y>44,(i,y)
    c.setStrokeColor(Y);c.line(M,43,W-M,43)
    text('치맥난장 2027 | 송도달빛축제공원 개최 예정 · 사용 승인 및 운영안 확정 전',M,25,9,G)
    c.setFont(font,9);c.drawRightString(W-M,25,f'{i:02d} / 12')
    c.showPage()
c.save()
assert (out/'proposal.pdf').stat().st_size>10000
print('Built Songdo festival site and 12-page proposal')
