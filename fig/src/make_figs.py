#!/usr/bin/env python3
# Generates the block diagrams of the report as draw.io sources (fig/src/*.drawio) and as SVG
# figures (fig/*.svg, converted to PDF by the Makefile). After editing a diagram in draw.io,
# export it as SVG to fig/<name>.svg instead of running this script again.

import base64
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.dirname(HERE)

FONT = 'Liberation Sans, Helvetica, Arial, sans-serif'

# Colors of the Croc block diagram
BOARD = '#F4F4F4'
SOC = '#E8E8E8'
DOMAIN = '#CCCCCC'
IO = '#8B1D6B'
XBAR = '#1F8A3B'
CORE_BG = '#D99694'
CORE = '#A93226'
DMA = '#A656A6'
MEM_BG = '#5B9BD5'
MEM = '#1F6FB4'
LINE = '#000000'

# Fill and stroke pairs for the detailed block diagrams
P_CORE = ('#F8CECC', '#B85450')
P_MEM = ('#DAE8FC', '#6C8EBF')
P_XBAR = ('#D5E8D4', '#82B366')
P_IO = ('#E1D5E7', '#9673A6')
P_REG = ('#FFF2CC', '#D6B656')
P_GRAY = ('#F5F5F5', '#666666')


class Diagram:
    def __init__(self, name, width, height):
        self.name = name
        self.width = width
        self.height = height
        self.items = []

    def box(self, x, y, w, h, label='', fill='none', stroke='none', color='#FFFFFF', size=16,
            bold=False, dashed=False, align='center', valign='middle', shape='rect',
            vertical=False, rounded=False):
        self.items.append(dict(kind='box', x=x, y=y, w=w, h=h, label=label, fill=fill,
                               stroke=stroke, color=color, size=size, bold=bold, dashed=dashed,
                               align=align, valign=valign, shape=shape, vertical=vertical,
                               rounded=rounded))

    def block(self, x, y, w, h, label, colors, size=15, bold=True, valign='middle', align='center',
              dashed=False):
        self.box(x, y, w, h, label, colors[0], colors[1], color='#000000', size=size, bold=bold,
                 align=align, valign=valign, dashed=dashed, rounded=True)

    def text(self, x, y, w, h, label, color='#000000', size=14, bold=False, align='center'):
        self.box(x, y, w, h, label, color=color, size=size, bold=bold, align=align)

    def image(self, x, y, w, h, path):
        with open(os.path.join(HERE, path), 'rb') as f:
            data = base64.b64encode(f.read()).decode()
        self.items.append(dict(kind='image', x=x, y=y, w=w, h=h, data=data))

    def edge(self, points, color=LINE, width=2, dashed=False, start=False, end=True):
        self.items.append(dict(kind='edge', points=points, color=color, width=width,
                               dashed=dashed, start=start, end=end))

    # draw.io source

    def drawio(self):
        cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        for i, it in enumerate(self.items, start=2):
            if it['kind'] == 'image':
                cells.append(
                    '<mxCell id="c%d" value="" style="shape=image;imageAspect=0;image=data:image/jpeg,%s;" '
                    'vertex="1" parent="1"><mxGeometry x="%g" y="%g" width="%g" height="%g" '
                    'as="geometry"/></mxCell>' % (i, it['data'], it['x'], it['y'], it['w'], it['h']))
            elif it['kind'] == 'box':
                style = ['whiteSpace=wrap', 'html=1', 'rounded=%d' % it['rounded'],
                         'fillColor=' + it['fill'], 'strokeColor=' + it['stroke'],
                         'fontColor=' + it['color'], 'fontSize=%d' % it['size'],
                         'fontFamily=Helvetica', 'align=' + it['align'],
                         'verticalAlign=' + it['valign']]
                if it['bold']:
                    style.append('fontStyle=1')
                if it['dashed']:
                    style.append('dashed=1')
                if it['align'] == 'left':
                    style.append('spacingLeft=6')
                if it['valign'] == 'top':
                    style.append('spacingTop=0')
                if it['shape'] == 'trapezoid':
                    style += ['shape=trapezoid', 'perimeter=trapezoidPerimeter',
                              'direction=south', 'size=0.1']
                if it['shape'] == 'mux_down':
                    style += ['shape=trapezoid', 'perimeter=trapezoidPerimeter', 'flipV=1',
                              'size=0.1']
                if it['shape'] == 'and':
                    style.append('shape=delay')
                if it['shape'] == 'dot':
                    style.append('ellipse')
                if it['shape'] == 'triangle':
                    style += ['triangle', 'direction=north']
                if it['shape'] == 'xor':
                    style.append('shape=orEllipse')
                if it['shape'] == 'arrow_down':
                    style += ['shape=singleArrow', 'direction=south', 'arrowWidth=0.5',
                              'arrowSize=0.4']
                if it['vertical']:
                    style.append('horizontal=0')
                value = html.escape(it['label'].replace('\n', '<br>'), quote=True)
                cells.append(
                    '<mxCell id="c%d" value="%s" style="%s;" vertex="1" parent="1">'
                    '<mxGeometry x="%g" y="%g" width="%g" height="%g" as="geometry"/></mxCell>'
                    % (i, value, ';'.join(style), it['x'], it['y'], it['w'], it['h']))
            else:
                pts = it['points']
                style = ['html=1', 'edgeStyle=none', 'rounded=0',
                         'strokeColor=' + it['color'], 'strokeWidth=%g' % it['width'],
                         'endArrow=' + ('block' if it['end'] else 'none'), 'endFill=1',
                         'startArrow=' + ('block' if it['start'] else 'none'), 'startFill=1']
                if it['dashed']:
                    style.append('dashed=1')
                way = ''.join('<mxPoint x="%g" y="%g"/>' % p for p in pts[1:-1])
                cells.append(
                    '<mxCell id="c%d" style="%s;" edge="1" parent="1">'
                    '<mxGeometry relative="1" as="geometry">'
                    '<mxPoint x="%g" y="%g" as="sourcePoint"/>'
                    '<mxPoint x="%g" y="%g" as="targetPoint"/>'
                    '%s</mxGeometry></mxCell>'
                    % (i, ';'.join(style), pts[0][0], pts[0][1], pts[-1][0], pts[-1][1],
                       '<Array as="points">%s</Array>' % way if way else ''))
        return ('<mxfile host="drawio"><diagram id="%s" name="%s">'
                '<mxGraphModel dx="%d" dy="%d" grid="1" gridSize="5" guides="1" page="1" '
                'pageWidth="%d" pageHeight="%d"><root>%s</root></mxGraphModel></diagram></mxfile>\n'
                % (self.name, self.name, self.width, self.height, self.width, self.height,
                   ''.join(cells)))

    # SVG figure

    def svg(self):
        out = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               'width="%d" height="%d" '
               'viewBox="0 0 %d %d">' % (self.width, self.height, self.width, self.height),
               '<defs>']
        colors = sorted({it['color'] for it in self.items if it['kind'] == 'edge'})
        for n, c in enumerate(colors):
            for tag, ref, path in (('e', 'M0,0 L10,5 L0,10 z', None), ('s', 'M10,0 L0,5 L10,10 z', None)):
                out.append('<marker id="%s%d" viewBox="0 0 10 10" refX="%s" refY="5" '
                           'markerWidth="9" markerHeight="9" orient="auto" '
                           'markerUnits="userSpaceOnUse"><path d="%s" fill="%s"/></marker>'
                           % (tag, n, '9' if tag == 'e' else '1', ref, c))
        out.append('</defs>')
        for it in self.items:
            if it['kind'] == 'image':
                out.append('<image x="%g" y="%g" width="%g" height="%g" preserveAspectRatio="none" '
                           'xlink:href="data:image/jpeg;base64,%s"/>'
                           % (it['x'], it['y'], it['w'], it['h'], it['data']))
        for it in self.items:
            if it['kind'] == 'box':
                out.append(self._svg_box(it))
        for it in self.items:
            if it['kind'] == 'edge':
                n = colors.index(it['color'])
                pts = ' '.join('%g,%g' % p for p in it['points'])
                attrs = 'fill="none" stroke="%s" stroke-width="%g"' % (it['color'], it['width'])
                if it['dashed']:
                    attrs += ' stroke-dasharray="6,4"'
                if it['end']:
                    attrs += ' marker-end="url(#e%d)"' % n
                if it['start']:
                    attrs += ' marker-start="url(#s%d)"' % n
                out.append('<polyline points="%s" %s/>' % (pts, attrs))
        out.append('</svg>\n')
        return '\n'.join(out)

    def _svg_box(self, it):
        x, y, w, h = it['x'], it['y'], it['w'], it['h']
        parts = []
        stroke = it['stroke']
        attrs = 'fill="%s" stroke="%s"' % (it['fill'], stroke)
        if stroke != 'none':
            attrs += ' stroke-width="1.5"'
        if it['rounded']:
            attrs += ' rx="7"'
        if it['dashed'] and stroke != 'none':
            attrs += ' stroke-dasharray="6,4"'
        if it['fill'] != 'none' or stroke != 'none':
            if it['shape'] == 'trapezoid':
                s = 0.1 * h
                parts.append('<polygon points="%g,%g %g,%g %g,%g %g,%g" %s/>'
                             % (x, y, x + w, y + s, x + w, y + h - s, x, y + h, attrs))
            elif it['shape'] == 'mux_down':
                s = 0.1 * w
                parts.append('<polygon points="%g,%g %g,%g %g,%g %g,%g" %s/>'
                             % (x, y, x + w, y, x + w - s, y + h, x + s, y + h, attrs))
            elif it['shape'] == 'and':
                parts.append('<path d="M%g,%g H%g A%g,%g 0 0 1 %g,%g H%g Z" %s/>'
                             % (x, y, x + w - h / 2, h / 2, h / 2, x + w - h / 2, y + h, x,
                                attrs))
            elif it['shape'] == 'triangle':
                parts.append('<polygon points="%g,%g %g,%g %g,%g" %s/>'
                             % (x, y + h, x + w / 2, y, x + w, y + h, attrs))
            elif it['shape'] == 'arrow_down':
                sx, hy = w / 4, y + 0.6 * h
                parts.append('<polygon points="%g,%g %g,%g %g,%g %g,%g %g,%g %g,%g %g,%g" %s/>'
                             % (x + sx, y, x + w - sx, y, x + w - sx, hy, x + w, hy,
                                x + w / 2, y + h, x, hy, x + sx, hy, attrs))
            elif it['shape'] == 'xor':
                cx, cy, r = x + w / 2, y + h / 2, w / 2
                parts.append('<circle cx="%g" cy="%g" r="%g" %s/>' % (cx, cy, r, attrs))
                parts.append('<path d="M%g,%g H%g M%g,%g V%g" stroke="%s" stroke-width="1.5"/>'
                             % (cx - r, cy, cx + r, cx, cy - r, cy + r, stroke))
            elif it['shape'] == 'dot':
                parts.append('<circle cx="%g" cy="%g" r="%g" %s/>'
                             % (x + w / 2, y + h / 2, w / 2, attrs))
            else:
                parts.append('<rect x="%g" y="%g" width="%g" height="%g" %s/>'
                             % (x, y, w, h, attrs))
        if it['label']:
            lines = it['label'].split('\n')
            lh = it['size'] * 1.2
            weight = 'bold' if it['bold'] else 'normal'
            if it['vertical']:
                cx, cy = x + w / 2, y + h / 2
                tx = ''.join('<tspan x="0" dy="%g">%s</tspan>'
                             % (lh if k else -lh * (len(lines) - 1) / 2, html.escape(l))
                             for k, l in enumerate(lines))
                parts.append('<text transform="translate(%g,%g) rotate(-90)" fill="%s" '
                             'font-family="%s" font-size="%g" font-weight="%s" '
                             'text-anchor="middle" dominant-baseline="central">%s</text>'
                             % (cx, cy, it['color'], FONT, it['size'], weight, tx))
            else:
                if it['align'] == 'left':
                    tx0, anchor = x + 6, 'start'
                elif it['align'] == 'right':
                    tx0, anchor = x + w - 6, 'end'
                else:
                    tx0, anchor = x + w / 2, 'middle'
                if it['valign'] == 'top':
                    ty0 = y + lh / 2 + 2
                elif it['valign'] == 'bottom':
                    ty0 = y + h - lh * (len(lines) - 0.5) - 2
                else:
                    ty0 = y + h / 2 - lh * (len(lines) - 1) / 2
                tx = ''.join('<tspan x="%g" y="%g">%s</tspan>'
                             % (tx0, ty0 + k * lh, html.escape(l)) for k, l in enumerate(lines))
                parts.append('<text fill="%s" font-family="%s" font-size="%g" font-weight="%s" '
                             'text-anchor="%s" dominant-baseline="central">%s</text>'
                             % (it['color'], FONT, it['size'], weight, anchor, tx))
        return '\n'.join(parts)

    def write(self):
        with open(os.path.join(HERE, self.name + '.drawio'), 'w') as f:
            f.write(self.drawio())
        with open(os.path.join(FIG, self.name + '.svg'), 'w') as f:
            f.write(self.svg())


def flipflop(d, x, y):
    d.box(x, y, 50, 46, '', P_REG[0], P_REG[1])
    d.box(x + 17, y + 37, 16, 9, '', 'none', P_REG[1], shape='triangle')
    d.text(x + 2, y + 12, 16, 20, 'D', size=14)
    d.text(x + 32, y + 12, 16, 20, 'Q', size=14)


def dot(d, x, y):
    d.box(x - 4, y - 4, 8, 8, '', '#000000', '#000000', shape='dot')


def architecture():
    d = Diagram('cheriot_croc_arch', 1080, 810)

    # Hierarchy
    d.box(0, 0, 1080, 810, 'board', BOARD, color='#000000', size=17, align='left', valign='top')
    d.box(60, 60, 960, 640, 'croc_soc', SOC, color='#000000', size=17, align='left', valign='top')
    d.box(80, 90, 760, 590, 'croc_domain', DOMAIN, color='#000000', size=17, align='left',
          valign='top')
    d.box(860, 90, 140, 590, 'user_domain', DOMAIN, color='#000000', size=17, align='left',
          valign='top')

    # Debug path
    d.box(340, 105, 120, 42, 'JTAG', IO, size=20)
    d.box(340, 170, 120, 42, 'Debug', IO, size=20)

    # Core
    d.box(560, 105, 180, 118, 'core_wrap', CORE_BG, color='#000000', size=16, align='left',
          valign='top')
    d.box(575, 132, 150, 76, 'CHERIoT-Ibex\n(incl. TRVK)', CORE, size=17)

    # Revocation bitmap next to the core, reached by the crossbar and by the core's TRVK port
    d.box(755, 145, 75, 75, 'Revoc.\nBitmap', MEM, size=14)

    # Interconnect
    d.box(320, 250, 510, 44, 'OBI Crossbar', XBAR, size=20)
    d.box(245, 235, 48, 330, 'OBI Demux', XBAR, size=18, shape='trapezoid', vertical=True)

    # Peripherals
    for k, name in enumerate(['Bootrom', 'CLINT', 'SoC Regs', 'UART', 'GPIO', 'Timer']):
        d.box(110, 262 + 46 * k, 120, 36, name, IO, size=17)
        d.edge([(245, 280 + 46 * k), (232, 280 + 46 * k)])

    # Optional DMA
    d.box(320, 480, 100, 50, 'iDMA', DMA, stroke='#555555', size=18, dashed=True)

    # Memory system replacing the SRAM banks
    d.box(450, 315, 380, 300, 'HyperRAM\nMemory System', MEM_BG, color='#FFFFFF', size=15,
          align='left', valign='bottom')
    for k, name in enumerate(['I-Cache', 'D-Cache', 'JTAG\nAdapter', 'HyperRAM\nInit']):
        d.box(465 + 90 * k, 335, 80, 52, name, MEM, size=14)
    d.box(465, 430, 350, 40, 'Cache Memory Arbiter', XBAR, size=17, shape='mux_down')
    d.box(465, 505, 350, 50, 'HyperBus Controller (2 PHYs)', IO, size=17)

    # Off-chip memory
    d.box(540, 735, 200, 50, 'HyperRAM', '#FFFFFF', '#000000', color='#000000', size=16)

    # External pins
    d.edge([(400, 30), (400, 105)], IO, start=True)
    d.text(412, 18, 70, 22, 'jtag*', size=16, align='left')
    d.edge([(40, 418), (110, 418)], IO, start=True)
    d.text(20, 394, 70, 22, 'uart*', size=16, align='left')
    d.edge([(40, 464), (110, 464)], IO, start=True)
    d.text(20, 440, 70, 22, 'gpio*', size=16, align='left')
    d.edge([(640, 555), (640, 735)], IO, start=True)
    d.text(650, 695, 80, 22, 'hyper*', size=16, align='left')

    # Debug and core connections
    d.edge([(400, 147), (400, 170)])
    d.edge([(400, 212), (400, 250)])
    d.edge([(269, 250), (269, 191), (340, 191)])
    d.edge([(625, 208), (625, 250)])
    d.edge([(675, 208), (675, 250)])
    d.edge([(725, 182), (755, 182)], start=True)
    d.edge([(792, 250), (792, 220)])

    # User domain and interrupts
    d.edge([(880, 265), (830, 265)])
    d.text(885, 240, 100, 20, 'mgr_obi*', size=14, align='left')
    d.edge([(830, 282), (880, 282)])
    d.text(885, 284, 100, 20, 'sbr_obi*', size=14, align='left')
    d.edge([(858, 135), (740, 135)])
    d.text(862, 124, 80, 22, 'irqs', size=16, align='left')

    # Crossbar to the peripheral demux and the memory system
    d.edge([(320, 272), (293, 272)])
    for k in range(3):
        d.edge([(505 + 90 * k, 294), (505 + 90 * k, 335)])
    for k in range(4):
        d.edge([(505 + 90 * k, 387), (505 + 90 * k, 430)])
    d.edge([(640, 470), (640, 505)])

    # Optional DMA connections
    d.edge([(350, 480), (350, 294)], dashed=True, color='#555555')
    d.edge([(390, 480), (390, 294)], dashed=True, color='#555555')
    d.edge([(269, 565), (269, 590), (370, 590), (370, 530)], dashed=True, color='#555555')
    d.write()


def core_integration():
    d = Diagram('core_integration', 960, 420)
    d.box(10, 10, 940, 400, 'croc_domain', 'none', '#666666', color='#000000', size=18,
          bold=True, dashed=True, align='left', valign='top')

    # SoC control registers, new ones highlighted
    d.block(30, 50, 220, 300, 'SoC Control', P_GRAY, size=19, valign='top')
    regs = ['BOOTADDR', 'FETCHEN', 'CORESTATUS', 'BOOTMODE', 'SRAM_DLY', 'INFO',
            'CHERIOT_ENABLE', 'EXCEPTION_CAUSE', 'EXCEPTION_TVAL', 'EXCEPTION_MEPC',
            'HYPERRAM_INIT']
    for k, name in enumerate(regs):
        fill = P_MEM[0] if k >= 6 else '#FFFFFF'
        d.box(50, 85 + 22 * k, 180, 22, name, fill, '#666666', color='#000000', size=16)
    d.text(236, 206, 90, 18, 'set-only', size=16, align='left')

    # Core
    d.block(310, 50, 350, 240, 'core_wrap', P_CORE, size=19, valign='top', align='left')
    d.box(325, 80, 320, 195, 'CHERIoT-Ibex', '#FFFFFF', P_CORE[1], color='#000000', size=19,
          bold=True, valign='top', rounded=True)
    d.text(329, 107, 150, 22, 'fetch_enable_i', size=17, align='left')
    d.text(329, 217, 150, 22, 'cheriot_enable_i', size=17, align='left')
    d.text(370, 107, 275, 22, 'instr: ecc', size=17, align='right')
    d.text(370, 157, 275, 22, 'data: cap_tag, is_cap_access, ecc', size=17, align='right')
    d.text(370, 217, 275, 22, 'trvk: ecc', size=17, align='right')
    d.edge([(230, 118), (325, 118)], width=1.3)
    d.edge([(230, 228), (325, 228)], width=1.3)

    # Interconnect and subordinates
    d.block(715, 50, 40, 300, 'OBI Crossbar', P_XBAR, size=19)
    d.items[-1]['vertical'] = True
    d.edge([(645, 118), (715, 118)], width=1.3)
    d.edge([(645, 168), (715, 168)], width=1.3, start=True)
    d.block(780, 50, 160, 110, 'Boot ROM', P_IO, size=19, valign='top')
    d.box(790, 82, 140, 28, 'RV32 trap vectors', '#FFFFFF', '#666666', color='#000000', size=15)
    d.box(790, 118, 140, 28, 'CHERIoT trap entry', P_MEM[0], '#666666', color='#000000',
          size=15)
    d.block(780, 180, 160, 60, 'Memory System', P_MEM, size=19)
    d.block(780, 260, 160, 90, 'Revocation\nBitmap', P_MEM, size=19)
    for y in (105, 210, 305):
        d.edge([(755, y), (780, y)], width=1.3, start=True)
    d.edge([(735, 50), (735, 32), (140, 32), (140, 50)], width=1.3, start=True)

    # Direct port of the load filter
    d.edge([(645, 228), (685, 228), (685, 385), (860, 385), (860, 350)], width=1.3, start=True)
    d.text(692, 362, 165, 20, 'load filter lookup', size=17, align='left')
    d.write()


def tag_transport():
    d = Diagram('tag_transport', 1000, 430)
    w = 1.3

    # Core: the LSU combines the tags of both words, the load filter passes them through
    d.block(20, 20, 360, 220, 'CHERIoT-Ibex', P_CORE, size=19, valign='top', align='left')
    d.box(35, 55, 205, 170, 'LSU', '#FFFFFF', P_CORE[1], color='#000000', size=18, bold=True,
          valign='top', rounded=True)
    flipflop(d, 62, 150)
    d.text(42, 200, 90, 18, '1st word', size=14)
    d.box(160, 135, 40, 50, '&', '#FFFFFF', '#000000', color='#000000', size=18, shape='and')
    d.edge([(240, 110), (150, 110), (150, 147), (160, 147)], width=w)
    d.edge([(150, 110), (48, 110), (48, 173), (62, 173)], width=w)
    d.box(146, 106, 8, 8, '', '#000000', '#000000', shape='dot')
    d.text(154, 113, 80, 18, '2nd word', size=14, align='left')
    d.edge([(112, 173), (160, 173)], width=w)
    d.edge([(200, 160), (234, 160)], width=w)
    d.text(198, 164, 42, 18, 'valid', size=14)
    d.box(260, 55, 105, 170, 'Load\nFilter', '#FFFFFF', P_CORE[1], color='#000000', size=18,
          bold=True, rounded=True)
    d.edge([(240, 80), (260, 80)], width=w)
    d.edge([(260, 110), (240, 110)], width=w)

    # Data port
    d.edge([(365, 80), (560, 80)], width=w)
    d.text(372, 56, 185, 20, 'cap_tag, is_cap_access', size=16, align='left')
    d.edge([(560, 110), (365, 110)], width=w)
    d.text(372, 112, 185, 20, 'cap_tag', size=16, align='left')

    # Managers without tag support
    d.block(20, 270, 200, 50, 'Debug Module', P_IO, size=18)
    d.box(290, 280, 150, 30, 'cap_tag := 0', P_REG[0], P_REG[1], color='#000000', size=16)
    d.edge([(220, 295), (290, 295)], width=w)
    d.edge([(440, 295), (560, 295)], width=w)
    d.block(20, 350, 200, 50, 'iDMA', P_IO, size=18, dashed=True)
    d.box(290, 352, 150, 46, 'cap_tag := 0\necc(wdata, 0)', P_REG[0], P_REG[1], color='#000000',
          size=16)
    d.edge([(220, 375), (290, 375)], width=w)
    d.edge([(440, 375), (560, 375)], width=w)

    d.block(560, 20, 40, 390, 'OBI Crossbar', P_XBAR, size=19)
    d.items[-1]['vertical'] = True

    # Subordinates
    d.block(660, 20, 320, 170, 'Memory System', P_MEM, size=19, valign='top')
    for k, name in enumerate(['upper word', 'lower word']):
        y = 58 + 36 * k
        d.box(675, y, 170, 36, name, '#FFFFFF', '#666666', color='#000000', size=16)
        d.box(845, y, 50, 36, 'tag', P_REG[0], P_REG[1], color='#000000', size=16)
        d.box(895, y, 70, 36, 'ecc', P_GRAY[0], '#666666', color='#000000', size=16)
    d.text(675, 140, 290, 36, 'one tag per 32-bit word', size=17)
    d.edge([(600, 100), (660, 100)], width=w, start=True)
    for y, name in ((260, 'Peripherals'), (350, 'Revocation\nBitmap')):
        d.box(625, y - 25, 140, 50, 'cap_tag := 0\necc(rdata, 0)', P_REG[0], P_REG[1],
              color='#000000', size=16)
        d.block(800, y - 30, 180, 60, name, P_IO if y == 260 else P_MEM, size=18)
        d.edge([(625, y), (600, y)], width=w)
        d.edge([(800, y), (765, y)], width=w)
    d.write()


def revocation():
    d = Diagram('revocation', 1040, 360)
    w = 1.3

    d.block(20, 20, 40, 330, 'OBI Crossbar', P_XBAR, size=19)
    d.items[-1]['vertical'] = True

    # Load filter between the data port and the LSU
    d.block(100, 20, 920, 195, 'CHERIoT-Ibex', P_CORE, size=19, valign='top', align='left')
    d.box(115, 50, 745, 150, 'Load Filter', '#FFFFFF', P_CORE[1], color='#000000', size=18,
          bold=True, valign='top', align='left', rounded=True)
    d.box(880, 50, 125, 150, 'LSU', '#FFFFFF', P_CORE[1], color='#000000', size=18, bold=True,
          rounded=True)
    d.edge([(60, 85), (880, 85)], width=w)
    d.text(470, 63, 170, 20, 'rdata, cap_tag', size=16)
    for x in (205, 755):
        d.box(x - 4, 81, 8, 8, '', '#000000', '#000000', shape='dot')
        d.edge([(x, 85), (x, 120)], width=w)
    for x, wd, name in ((140, 130, 'decode base'), (300, 150, '(base - heap) / 8 B'),
                        (520, 110, 'select bit'), (680, 150, 'tag & !revoked')):
        d.box(x, 120, wd, 40, name, P_GRAY[0], '#666666', color='#000000', size=15)
    d.edge([(270, 140), (300, 140)], width=w)
    d.edge([(450, 140), (520, 140)], width=w)
    d.text(452, 118, 66, 20, 'bit index', size=15)
    d.edge([(630, 140), (680, 140)], width=w)
    d.edge([(830, 140), (880, 140)], width=w)

    # Bitmap on chip, written by the allocator and read by the load filter
    d.block(340, 230, 340, 120, 'Revocation Bitmap', P_MEM, size=18, valign='bottom',
            align='left')
    d.box(355, 240, 310, 50, 'SRAM 256 x 32 bit, 1 bit per 8 B', '#FFFFFF', '#666666',
          color='#000000', size=16)
    d.edge([(375, 160), (375, 240)], width=w)
    d.text(382, 168, 120, 20, 'word address', size=15, align='left')
    d.edge([(575, 240), (575, 160)], width=w)
    d.text(582, 168, 80, 20, 'word', size=15, align='left')
    d.edge([(60, 265), (355, 265)], width=w)
    d.text(70, 242, 220, 20, 'allocator writes bits', size=16, align='left')
    d.write()


def cache_org():
    d = Diagram('cache_org', 880, 290)
    w = 1.3

    # Address split of the data cache
    for x, wd, name, bits in ((60, 400, 'tag', '31:10'), (460, 100, 'set', '9:6'),
                              (560, 100, 'record', '5:3'), (660, 60, 'word', '2'),
                              (720, 80, 'byte', '1:0')):
        d.text(x, 14, wd, 20, bits, size=14)
        d.box(x, 36, wd, 40, name, '#FFFFFF', '#666666', color='#000000', size=16)

    # One set with its two ways: metadata in flip-flops, line of eight records in SRAM
    d.block(60, 130, 790, 145, 'set s', P_GRAY, size=16, valign='top', align='left')
    line = (('record 0', 95), ('record 1', 95), ('...', 50), ('record r', 95), ('...', 50),
            ('record 7', 95))
    for k, name in enumerate(['way 0', 'way 1']):
        y = 170 + 56 * k
        d.text(75, y + 8, 60, 20, name, size=15, align='left')
        d.box(140, y, 120, 36, 'tag', '#FFFFFF', '#666666', color='#000000', size=15)
        d.box(260, y, 30, 36, 'V', '#FFFFFF', '#666666', color='#000000', size=15)
        d.box(290, y, 30, 36, 'D', '#FFFFFF', '#666666', color='#000000', size=15)
        x = 350
        for label, wd in line:
            fill = P_REG[0] if label == 'record r' else P_MEM[0]
            d.box(x, y, wd, 36, label, fill, '#666666', color='#000000', size=14)
            x += wd
    d.edge([(510, 76), (510, 130)], width=w)
    d.edge([(637, 76), (637, 170)], width=w)
    d.write()


def address_map():
    d = Diagram('address_map', 1000, 430)
    x0, w = 235, 1.3

    def memory(y, bar_y, title, line_w, labels, label_y):
        d.block(20, y, 960, 120, '', P_GRAY)
        d.text(30, y + 38, 150, 44, title, size=16, bold=True, align='left')
        for k in range(3):
            fill = P_REG[0] if k == 1 else P_MEM[0]
            d.box(x0 + line_w * k, bar_y, line_w, 40, 'line %d' % k, fill, '#666666',
                  color='#000000', size=15)
        d.text(x0 + 3 * line_w + 5, bar_y, 40, 40, '...', size=15, align='left')
        for k, label in enumerate(labels):
            d.text(x0 + line_w * k - 60, label_y, 120, 20, label, size=14)

    memory(15, 75, 'Core Address\nSpace', 176,
           ['0x8000_0000', '0x8000_0040', '0x8000_0080', '0x8000_00C0'], 47)
    memory(295, 310, 'HyperRAM', 220,
           ['0x8000_0000', '0x8000_0050', '0x8000_00A0', '0x8000_00F0'], 357)

    # The arbiter translates every logical line address into its physical address
    d.block(20, 150, 960, 130, 'Memory Arbiter', P_XBAR, size=16, align='left')
    d.box(424, 198, 150, 36, 'logical address', '#FFFFFF', '#666666', color='#000000', size=15)
    d.box(710, 198, 150, 36, 'physical address', '#FFFFFF', '#666666', color='#000000', size=15)
    d.edge([(574, 216), (710, 216)], width=w)
    gray = '#666666'
    for k in range(4):
        d.edge([(x0 + 176 * k, 115), (x0 + 176 * k, 172)], color=gray, width=w, dashed=True,
               end=False)
        d.edge([(x0 + 220 * k, 258), (x0 + 220 * k, 310)], color=gray, width=w, dashed=True)
    d.edge([(x0, 172), (x0 + 3 * 176, 172)], color=gray, width=w, dashed=True, end=False)
    d.edge([(499, 172), (499, 198)], color=gray, width=w, dashed=True)
    d.edge([(785, 234), (785, 258)], color=gray, width=w, dashed=True, end=False)
    d.edge([(x0, 258), (x0 + 3 * 220, 258)], color=gray, width=w, dashed=True, end=False)
    for x, y in ((x0 + 176, 172), (499, 172), (x0 + 352, 172), (x0 + 220, 258), (x0 + 440, 258),
                 (785, 258)):
        dot(d, x, y)
    d.write()


def program_loading():
    d = Diagram('program_loading', 1000, 410)
    w = 1.3

    # Managers and crossbar
    d.block(20, 45, 170, 50, 'Debug Module', P_IO, size=16)
    d.block(20, 185, 170, 110, 'CHERIoT-Ibex', P_CORE, size=16, valign='top')
    d.text(30, 222, 150, 20, 'data port', size=14, align='left')
    d.text(30, 262, 150, 20, 'instruction port', size=14, align='left')
    d.block(240, 20, 40, 290, 'OBI Crossbar', P_XBAR, size=16)
    d.items[-1]['vertical'] = True

    # Memory system: initialization unit and loader write the HyperRAM directly
    d.block(330, 20, 250, 110, 'JTAG Adapter', P_MEM, size=16, valign='top')
    d.box(345, 55, 220, 26, 'write buffer, 4 words', '#FFFFFF', '#666666', color='#000000',
          size=14)
    d.box(345, 85, 220, 26, 'tag 0, ECC bits', P_REG[0], P_REG[1], color='#000000', size=14)
    d.block(330, 160, 250, 60, 'D-Cache', P_MEM, size=16)
    d.block(330, 245, 250, 60, 'I-Cache', P_MEM, size=16)
    d.block(330, 330, 250, 60, 'HyperRAM Init', P_MEM, size=16)
    d.box(630, 20, 44, 370, 'Memory Arbiter', P_XBAR[0], P_XBAR[1], color='#000000', size=16,
          bold=True, shape='trapezoid', vertical=True)
    d.block(730, 90, 250, 150, 'HyperRAM', P_GRAY, size=16, valign='top')
    d.box(745, 125, 220, 40, 'program image', P_MEM[0], '#666666', color='#000000', size=15)
    d.box(745, 175, 220, 50, 'zero records', '#FFFFFF', '#666666', color='#000000', size=15)

    # Initialization, loading and fetch paths
    d.edge([(580, 360), (630, 360)], MEM, width=2)
    d.text(585, 336, 45, 20, 'init', size=14)
    d.edge([(674, 200), (745, 200)], MEM, width=2)
    d.edge([(190, 70), (240, 70)], IO, width=2)
    d.edge([(280, 70), (330, 70)], IO, width=2)
    d.edge([(580, 70), (630, 70)], IO, width=2)
    d.edge([(674, 135), (745, 135)], IO, width=2)
    d.text(285, 46, 45, 20, 'load', size=14)
    d.edge([(190, 230), (240, 230)], width=w, start=True)
    d.edge([(280, 190), (330, 190)], width=w, start=True)
    d.edge([(580, 190), (630, 190)], width=w, start=True)
    d.edge([(745, 155), (674, 155)], CORE, width=2)
    d.edge([(630, 275), (580, 275)], CORE, width=2)
    d.edge([(330, 275), (280, 275)], CORE, width=2)
    d.edge([(240, 270), (190, 270)], CORE, width=2)
    d.text(285, 280, 45, 20, 'fetch', size=14)
    d.write()


def hyperbus():
    d = Diagram('hyperbus', 1000, 400)
    w = 1.3

    d.box(20, 40, 44, 280, 'Memory Arbiter', P_XBAR[0], P_XBAR[1], color='#000000', size=16,
          bold=True, shape='trapezoid', vertical=True)

    # Controller: midend with the host interface, backend with two PHYs in lockstep
    d.block(110, 20, 530, 330, 'HyperBus Controller', P_IO, size=17, valign='top')
    d.box(130, 60, 220, 150, 'Midend', '#FFFFFF', P_IO[1], color='#000000', size=16, bold=True,
          valign='top', rounded=True)
    for k, name in enumerate(['write adapter', 'read adapter', 'write buffer, 64 B']):
        d.box(145, 95 + 34 * k, 190, 28, name, P_GRAY[0], '#666666', color='#000000', size=14)
    d.box(130, 240, 220, 90, 'Configuration', '#FFFFFF', P_IO[1], color='#000000', size=16,
          bold=True, valign='top', rounded=True)
    d.box(145, 275, 190, 28, 'latency, timing', P_GRAY[0], '#666666', color='#000000', size=14)
    d.box(380, 60, 240, 270, 'Backend', '#FFFFFF', P_IO[1], color='#000000', size=16, bold=True,
          valign='top', rounded=True)
    d.box(470, 100, 130, 70, 'PHY 0\n8-bit DDR', P_IO[0], P_IO[1], color='#000000', size=15)
    d.box(470, 220, 130, 70, 'PHY 1\n8-bit DDR', P_IO[0], P_IO[1], color='#000000', size=15)

    # Each PHY transfers one half of every 32-bit word
    d.edge([(350, 170), (400, 170)], width=w, start=True, end=False)
    d.edge([(400, 170), (400, 135), (470, 135)], width=w, start=False)
    d.edge([(400, 170), (400, 255), (470, 255)], width=w)
    dot(d, 400, 170)
    d.text(405, 111, 65, 20, '16 bit', size=13)
    d.text(405, 231, 65, 20, '16 bit', size=13)

    # Host interface, drain handshake and configuration access
    d.edge([(64, 100), (130, 100)], width=w)
    d.text(66, 77, 62, 20, 'cmd', size=14)
    d.edge([(64, 160), (130, 160)], width=w, start=True)
    d.text(66, 137, 62, 20, 'words', size=14)
    d.edge([(130, 262), (64, 262)], width=w)
    d.text(66, 239, 62, 20, 'drain', size=14)
    d.edge([(240, 385), (240, 330)], width=w)
    d.text(250, 362, 200, 20, 'from OBI crossbar', size=14, align='left')

    # Two HyperRAM devices, one per PHY
    for y, name in ((95, 'HyperRAM 0'), (215, 'HyperRAM 1')):
        d.block(780, y, 200, 80, name, P_GRAY, size=16)
        d.edge([(600, y + 40), (780, y + 40)], IO, width=2, start=True)
        d.text(640, y + 16, 140, 20, 'CK, CS, RWDS, DQ', size=13)
    d.write()


def fpga_board():
    d = Diagram('fpga_board', 1000, 720)
    scale, x0, y0 = 700 / 1380, 244, 10
    d.image(x0, y0, 1010 * scale, 700, 'genesys2_photo.jpg')

    def callout(label, tx, ty, align, targets):
        anchor = tx + 230 if align == 'right' else tx - 8
        for px, py in targets:
            x, y = x0 + px * scale, y0 + py * scale
            d.edge([(anchor, ty), (x, y)], color='#000000', width=4, end=False)
            d.edge([(anchor, ty), (x, y)], color='#FFC000', width=2, end=False)
            d.box(x - 6, y - 6, 12, 12, '', '#FFC000', '#000000', shape='dot')
        d.text(tx if align == 'right' else tx, ty - 22, 230, 44, label, size=17, align=align)

    callout('4 HyperRAM devices\n(4 x 512 Mbit)', 0, 70, 'right', [(570, 96), (480, 346)])
    callout('PULP FMC board', 770, 120, 'left', [(720, 200)])
    callout('power', 0, 590, 'right', [(80, 1150)])
    callout('UART (USB)', 0, 660, 'right', [(300, 1265)])
    callout('Kintex-7 FPGA\n(below the fan)', 770, 314, 'left', [(600, 600)])
    callout('JTAG (USB)', 770, 650, 'left', [(660, 1235)])
    d.write()


def record():
    d = Diagram('memory_record', 900, 250)
    bit = 9.5
    x0, y0, h = 60, 60, 46

    def field(x, bits, label, colors):
        d.box(x, y0, bits * bit, h, label, colors[0], colors[1], color='#000000', size=17)
        return x + bits * bit

    d.text(x0, 14, 80, 20, 'bit 79', size=15, align='left')
    d.text(x0 + 80 * bit - 60, 14, 60, 20, 'bit 0', size=15, align='right')
    lo = 0
    for bits, rng in ((7, '79:73'), (1, '72'), (32, '71:40'), (7, '39:33'), (1, '32'), (32, '31:0')):
        if bits > 1:
            d.text(x0 + lo * bit, 38, bits * bit, 20, rng, size=14)
        lo += bits
    x = x0
    x = field(x, 7, 'ECC', P_GRAY)
    x = field(x, 1, '', P_REG)
    x = field(x, 32, 'upper data word', P_MEM)
    x = field(x, 7, 'ECC', P_GRAY)
    x = field(x, 1, '', P_REG)
    x = field(x, 32, 'lower data word', P_MEM)
    d.edge([(x0 + 7.5 * bit, y0 + h + 22), (x0 + 7.5 * bit, y0 + h + 2)], width=1.3)
    d.edge([(x0 + 47.5 * bit, y0 + h + 22), (x0 + 47.5 * bit, y0 + h + 2)], width=1.3)
    d.text(x0 + 7.5 * bit - 60, y0 + h + 22, 120, 20, 'tag [72]', size=15)
    d.text(x0 + 47.5 * bit - 60, y0 + h + 22, 120, 20, 'tag [32]', size=15)

    # Two records fill five 32-bit HyperBus words
    y1 = 170
    word = 32 * bit * 0.5
    half = 40 * bit
    d.box(x0, y1, half, 40, '', P_XBAR[0])
    d.box(x0 + half, y1, half, 40, '', P_REG[0])
    for k in range(5):
        d.box(x0 + k * word, y1, word, 40, 'word %d' % k, 'none', '#666666', color='#000000',
              size=16)
    d.box(x0, y1 + 40, half, 22, 'record n', 'none', color='#000000', size=15)
    d.box(x0 + half, y1 + 40, half, 22, 'record n+1', 'none', color='#000000', size=15)
    d.write()


def ecc_path():
    d = Diagram('ecc_path', 1040, 380)
    w = 1.3

    def xor(x, y, label):
        d.box(x, y, 30, 30, '', '#FFFFFF', '#000000', shape='xor')
        d.text(x - 40, y + 40, 110, 18, label, size=14)
        d.edge([(x + 15, y + 40), (x + 15, y + 30)], width=w)

    # Core: the only place that encodes and checks
    d.block(20, 20, 340, 340, 'CHERIoT-Ibex', P_CORE, size=19, valign='top', align='left')
    d.box(40, 60, 140, 50, 'SECDED\nencode', P_REG[0], P_REG[1], color='#000000', size=16)
    xor(230, 70, '0x43 if tag')
    d.edge([(180, 85), (230, 85)], width=w)
    d.edge([(260, 85), (450, 85)], width=w)
    d.text(368, 62, 60, 20, 'store', size=15, align='left')
    d.box(40, 140, 140, 50, 'SECDED\ncheck', P_REG[0], P_REG[1], color='#000000', size=16)
    xor(230, 150, '0x43 if tag')
    d.edge([(450, 165), (260, 165)], width=w)
    d.text(368, 142, 60, 20, 'load', size=15, align='left')
    d.edge([(230, 165), (180, 165)], width=w)
    d.box(40, 275, 140, 50, 'SECDED\ncheck', P_REG[0], P_REG[1], color='#000000', size=16)
    d.text(368, 277, 60, 20, 'fetch', size=15, align='left')
    d.edge([(110, 190), (110, 228)], width=w)
    d.edge([(110, 275), (110, 240)], width=w)
    d.text(118, 225, 60, 18, 'alert', size=14, align='left')

    # Data cache: partial stores update the ECC bits before they reach the SRAM
    d.block(430, 20, 260, 200, 'Data Cache', P_MEM, size=18, valign='top')
    d.box(450, 60, 220, 50, 'merge ecc for\npartial stores (2.1)', P_REG[0], P_REG[1],
          color='#000000', size=15)
    d.box(450, 140, 220, 50, 'SRAM: 40-bit words', '#FFFFFF', '#666666', color='#000000',
          size=16)
    d.edge([(560, 110), (560, 140)], width=w)
    d.edge([(670, 165), (760, 165)], width=w, start=True)

    # Instruction cache: removes the tag term, the instruction port has no tag
    d.block(430, 245, 260, 115, 'Instruction Cache', P_MEM, size=18, valign='top')
    d.box(450, 278, 220, 44, 'SRAM: 40-bit words', '#FFFFFF', '#666666', color='#000000',
          size=16)
    d.edge([(760, 300), (670, 300)], width=w)
    d.edge([(450, 300), (180, 300)], width=w)

    # HyperRAM stores the code words unchanged
    d.block(760, 20, 260, 340, 'HyperRAM', P_GRAY, size=18, valign='top')
    for k in range(5):
        y = 70 + 44 * k
        d.box(780, y, 130, 36, 'data', P_MEM[0], '#666666', color='#000000', size=15)
        d.box(910, y, 36, 36, 'tag', P_REG[0], '#666666', color='#000000', size=13)
        d.box(946, y, 54, 36, 'ecc', '#FFFFFF', '#666666', color='#000000', size=15)
    d.text(780, 300, 220, 44, '40-bit code words,\nstored unchanged', size=15)
    d.write()


if __name__ == '__main__':
    architecture()
    core_integration()
    tag_transport()
    revocation()
    record()
    ecc_path()
    cache_org()
    address_map()
    program_loading()
    hyperbus()
    fpga_board()
