from flask import Flask, request, jsonify, send_file
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from bidi.algorithm import get_display
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
import io, base64, json, os

app = Flask(__name__)

pdfmetrics.registerFont(TTFont('FS',  'FreeSans.ttf'))
pdfmetrics.registerFont(TTFont('FSB', 'FreeSansBold.ttf'))

W, H = A4
M = 14*mm

BG     = (0.051, 0.067, 0.090)
CARD   = (0.086, 0.106, 0.133)
CARD2  = (0.110, 0.133, 0.188)
ACC    = (0.941, 0.647, 0.000)
ACC2   = (0.878, 0.361, 0.165)
OK     = (0.247, 0.729, 0.314)
WARN   = (0.824, 0.600, 0.133)
DANGER = (0.973, 0.318, 0.286)
WHITE  = (0.902, 0.929, 0.953)
MUTED  = (0.490, 0.522, 0.565)
BLACK  = (0, 0, 0)

def h(text):
    return get_display(str(text)) if text else ''

def generate_pdf(data):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = [H - M]

    def bg():
        c.setFillColorRGB(*BG)
        c.rect(0, 0, W, H, fill=1, stroke=0)

    def footer():
        c.setFillColorRGB(*CARD2)
        c.rect(0, 0, W, 9*mm, fill=1, stroke=0)
        c.setFillColorRGB(*ACC)
        c.rect(0, 8.5*mm, W, 0.5*mm, fill=1, stroke=0)
        c.setFont('FS', 6.5); c.setFillColorRGB(*MUTED)
        c.drawCentredString(W/2, 3*mm,
            h('עיריית יהוד-מונוסון') + f' | {data.get("date","")} | ' + h(data.get('location','')))

    def new_page():
        footer(); c.showPage(); bg(); y[0] = H - M

    def chk(n):
        if y[0] - n < 14*mm: new_page()

    bg()

    # ── HEADER ──
    c.setFillColorRGB(*ACC2); c.rect(0, H-28*mm, W/2, 28*mm, fill=1, stroke=0)
    c.setFillColorRGB(*ACC);  c.rect(W/2, H-28*mm, W/2, 28*mm, fill=1, stroke=0)
    c.setFillColorRGB(*BLACK)
    c.setFont('FSB', 15); c.drawCentredString(W/2, H-12*mm, h('דוח בדיקה ויזואלית – חשמל'))
    c.setFont('FS',  9);  c.drawCentredString(W/2, H-18*mm, 'Visual Electrical Inspection Report')
    c.setFont('FS',  8);  c.drawCentredString(W/2, H-24*mm,
        h('עיריית יהוד-מונוסון') + ' | Yehud-Monosson Municipality')
    y[0] = H - 33*mm

    # ── META ──
    chk(14*mm)
    c.setFillColorRGB(*CARD2); c.rect(M, y[0]-12*mm, W-2*M, 12*mm, fill=1, stroke=0)
    c.setFillColorRGB(*ACC);   c.rect(W-M-3*mm, y[0]-12*mm, 3*mm, 12*mm, fill=1, stroke=0)
    c.setFont('FSB', 8.5); c.setFillColorRGB(*ACC)
    c.drawRightString(W-M-5*mm, y[0]-5*mm,  h(f'תאריך: {data.get("date","")}'))
    c.drawRightString(W-M-5*mm, y[0]-10*mm, h(f'בודק: {data.get("inspector","")}'))
    c.setFont('FS', 8); c.setFillColorRGB(*MUTED)
    c.drawString(M+4*mm, y[0]-7*mm, 'VISUAL INSPECTION ONLY')
    y[0] -= 16*mm

    def sec_head(he, en=''):
        chk(14*mm)
        c.setFillColorRGB(*CARD2); c.rect(M, y[0]-8*mm, W-2*M, 8*mm, fill=1, stroke=0)
        c.setFillColorRGB(*ACC);   c.rect(W-M-3*mm, y[0]-8*mm, 3*mm, 8*mm, fill=1, stroke=0)
        c.setFont('FSB', 9.5); c.setFillColorRGB(*ACC)
        label = f'{en} | {h(he)}' if en else h(he)
        c.drawRightString(W-M-5*mm, y[0]-5.5*mm, label)
        y[0] -= 12*mm

    def kv(label, val):
        chk(8*mm)
        c.setFillColorRGB(*CARD); c.rect(M, y[0]-7*mm, W-2*M, 7*mm, fill=1, stroke=0)
        c.setFont('FS', 8);   c.setFillColorRGB(*MUTED)
        c.drawRightString(W-M-3*mm, y[0]-4.5*mm, h(f'{label}:'))
        c.setFont('FSB', 8.5); c.setFillColorRGB(*WHITE)
        c.drawString(M+3*mm, y[0]-4.5*mm, str(val) if val else '—')
        y[0] -= 8*mm

    def check_row(text, checked):
        chk(9*mm)
        bc = OK if checked else (0.165, 0.196, 0.255)
        c.setFillColorRGB(*bc)
        c.rect(W-M-7*mm, y[0]-5*mm, 4*mm, 4*mm, fill=1, stroke=0)
        if checked:
            c.setFillColorRGB(*BLACK); c.setFont('FSB', 7)
            c.drawString(W-M-6.2*mm, y[0]-2.5*mm, 'v')
        c.setFillColorRGB(*(OK if checked else MUTED))
        c.setFont('FSB' if checked else 'FS', 8.5)
        c.drawRightString(W-M-9*mm, y[0]-4*mm, h(text))
        y[0] -= 7.5*mm

    def note_box(txt):
        if not txt or not txt.strip(): return
        chk(14*mm)
        words = txt.split()
        lines, line = [], ''
        for w in words:
            t = (line+' '+w).strip()
            if len(t) > 58: lines.append(line); line = w
            else: line = t
        if line: lines.append(line)
        bh = (len(lines)+1)*5*mm + 4*mm
        chk(bh)
        c.setFillColorRGB(0.063, 0.078, 0.110)
        c.rect(M, y[0]-bh, W-2*M, bh, fill=1, stroke=0)
        c.setFont('FSB', 7.5); c.setFillColorRGB(*MUTED)
        c.drawRightString(W-M-3*mm, y[0]-4*mm, h('הערות:'))
        c.setFont('FS', 7.5)
        for i, ln in enumerate(lines):
            c.drawRightString(W-M-3*mm, y[0]-(i+2)*5*mm, h(ln))
        y[0] -= bh + 2*mm

    def photo_grid(photos, label):
        if not photos: return
        chk(10*mm)
        c.setFont('FSB', 7.5); c.setFillColorRGB(*MUTED)
        c.drawRightString(W-M-3*mm, y[0]-4*mm, h(f'תמונות – {label}'))
        y[0] -= 7*mm
        cols, gap = 3, 3*mm
        iw = (W - 2*M - gap*(cols-1)) / cols
        ih = iw * 0.75
        col = 0
        for p in photos:
            chk(ih + 10*mm)
            px = M + col*(iw+gap)
            try:
                img_bytes = base64.b64decode(p['data'].split(',')[-1])
                c.drawImage(io.BytesIO(img_bytes), px, y[0]-ih, iw, ih,
                            preserveAspectRatio=True)
            except: pass
            c.setFillColorRGB(*CARD2)
            c.rect(px, y[0]-ih-6*mm, iw, 6*mm, fill=1, stroke=0)
            c.setFont('FS', 6); c.setFillColorRGB(*WHITE)
            cap = (p.get('caption') or f'{label} {col+1}')[:30]
            c.drawCentredString(px+iw/2, y[0]-ih-4*mm, h(cap))
            col += 1
            if col == cols: col = 0; y[0] -= ih + 8*mm
        if col > 0: y[0] -= ih + 8*mm

    # ── GENERAL ──
    sec_head('פרטים כלליים', 'GENERAL INFORMATION')
    kv('שם הבודק',  data.get('inspector',''))
    kv('מיקום',      data.get('location',''))
    kv('סוג מתקן',  data.get('facility',''))
    kv('גודל מתקן', data.get('size') or '—')
    y[0] -= 3*mm

    # ── SECTIONS ──
    SECTIONS = [
        ('לוחות חשמל',   '1. ELECTRICAL PANELS', 'panels',  'notes_panels',  'לוח'),
        ('נקודות צריכה', '2. POWER OUTLETS',      'sockets', 'notes_sockets', 'שקע'),
        ('מערכות תאורה', '3. LIGHTING SYSTEMS',   'lighting','notes_lighting','תאורה'),
        ('תשתיות',       '4. INFRASTRUCTURE',     'infra',   'notes_infra',   'תשתית'),
        ('בטיחות כללית', '5. GENERAL SAFETY',     'safety',  'notes_safety',  'בטיחות'),
    ]
    for he, en, cl_key, note_key, lbl in SECTIONS:
        sec_head(he, en)
        for item in data.get(cl_key, []):
            check_row(item['text'], item['checked'])
        note_box(data.get(note_key,''))
        photo_grid(data.get(f'photos_{cl_key}',[]), lbl)

    # ── DEFECTS ──
    sev_map = {0:'קריטי – סכנה מיידית', 1:'מהותי – ליקוי בטיחותי', 2:'קל – אסתטי/תחזוקתי'}
    sec_head('סיווג ליקויים', 'DEFECT CLASSIFICATION')
    kv('דרגת חומרה', sev_map.get(data.get('severity',-1),'לא סווג'))
    kv('יעד תיקון',  data.get('deadline') or '—')
    note_box(data.get('defects',''))

    # ── VERDICT ──
    verd = data.get('verdict', 0)
    vmap = {
        0: ('המתקן תקין לשימוש',           OK,     (0.078,0.235,0.137)),
        1: ('המתקן דורש תיקונים',          WARN,   (0.196,0.157,0.020)),
        2: ('המתקן אינו בטיחותי לשימוש',  DANGER, (0.216,0.059,0.059)),
    }
    vt, vfg, vbg = vmap.get(verd, vmap[0])
    chk(18*mm)
    c.setFillColorRGB(*vbg); c.rect(M, y[0]-14*mm, W-2*M, 14*mm, fill=1, stroke=0)
    c.setStrokeColorRGB(*vfg); c.setLineWidth(1.5)
    c.rect(M, y[0]-14*mm, W-2*M, 14*mm, fill=0, stroke=1)
    c.setFont('FSB', 13); c.setFillColorRGB(*vfg)
    c.drawCentredString(W/2, y[0]-9.5*mm, h(vt))
    y[0] -= 18*mm

    # ── SIGNATURES ──
    chk(55*mm)
    sec_head('חתימות', 'SIGNATURES')
    inspector = data.get('inspector','')
    rep = data.get('rep') or '—'

    c.setFont('FS', 8); c.setFillColorRGB(*MUTED)
    c.drawRightString(W-M-3*mm, y[0]-4*mm, h(f'חתימת הבודק: {inspector}'))
    y[0] -= 6*mm
    c.setFillColorRGB(1,1,1); c.rect(M, y[0]-22*mm, 85*mm, 22*mm, fill=1, stroke=0)
    c.setStrokeColorRGB(*MUTED); c.setLineWidth(0.3)
    c.rect(M, y[0]-22*mm, 85*mm, 22*mm, fill=0, stroke=1)
    if data.get('sig1'):
        try:
            c.drawImage(io.BytesIO(base64.b64decode(data['sig1'].split(',')[-1])),
                        M, y[0]-22*mm, 85*mm, 22*mm)
        except: pass
    y[0] -= 26*mm

    c.setFont('FS', 8); c.setFillColorRGB(*MUTED)
    c.drawRightString(W-M-3*mm, y[0]-4*mm, h(f'נציג עירייה: {rep}'))
    y[0] -= 6*mm
    c.setFillColorRGB(1,1,1); c.rect(M, y[0]-22*mm, 85*mm, 22*mm, fill=1, stroke=0)
    c.setStrokeColorRGB(*MUTED)
    c.rect(M, y[0]-22*mm, 85*mm, 22*mm, fill=0, stroke=1)
    if data.get('sig2'):
        try:
            c.drawImage(io.BytesIO(base64.b64decode(data['sig2'].split(',')[-1])),
                        M, y[0]-22*mm, 85*mm, 22*mm)
        except: pass

    footer(); c.save()
    buf.seek(0)
    return buf.read()

@app.route('/')
def index():
    with open('/home/claude/form.html') as f:
        return f.read()

@app.route('/generate_pdf', methods=['POST'])
def gen_pdf():
    data = request.get_json()
    pdf_bytes = generate_pdf(data)
    buf = io.BytesIO(pdf_bytes)
    date = data.get('date','report')
    loc  = data.get('location','site').replace(' ','_')[:15]
    return send_file(buf, mimetype='application/pdf',
                     as_attachment=True,
                     download_name=f'inspection_{loc}_{date}.pdf')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5050, debug=False)
