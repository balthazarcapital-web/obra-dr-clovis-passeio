# -*- coding: utf-8 -*-
"""Layout de móveis reais (kit Blender) com validação geométrica."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PL = json.loads((ROOT/'blender/plantas.json').read_text())
PREP = json.loads((ROOT/'qa/plantas_prep.json').read_text())

L, W, TF = 32.75, 17.28, 0.20
YFL = dict(terreo=1.48, pav2=5.16)
WALL = 0.15
DOOR_CLEAR = 1.0

# kit footprints (metros) no referencial do modelo: sx ao longo de X, sz ao longo de Y (frente = +Y)
KIT = {
    'mesa': (1.44, 0.76, 0.76, 'kit_mesa'),
    'cadeira': (0.50, 0.52, 0.88, 'kit_cadeira'),
    'cadeira_braco': (0.54, 0.52, 0.88, 'kit_cadeira_braco'),
    'cadeira_kids': (0.36, 0.36, 0.64, 'kit_cadeira_kids'),
    'maca': (1.90, 0.68, 0.86, 'kit_maca'),
    'vaso': (0.38, 0.68, 0.80, 'kit_vaso'),
    'lavatorio': (0.84, 0.52, 0.91, 'kit_lavatorio'),
    'espelho': (0.60, 0.04, 1.86, 'kit_espelho'),
    'poltrona': (0.78, 1.28, 1.12, 'kit_poltrona'),
    'sofa': (1.82, 0.80, 0.73, 'kit_sofa'),
    'sofa_2': (1.42, 0.80, 0.73, 'kit_sofa_2'),
    'balcao': (2.24, 0.74, 1.12, 'kit_balcao'),
    'banco': (1.52, 0.48, 0.82, 'kit_banco'),
    'banco_curto': (1.12, 0.48, 0.82, 'kit_banco_curto'),
    'armario': (0.92, 0.44, 1.78, 'kit_armario'),
    'armario_baixo': (0.82, 0.42, 1.08, 'kit_armario_baixo'),
    'planta': (0.42, 0.42, 0.91, 'kit_planta'),
    'quadro': (0.68, 0.04, 1.74, 'kit_quadro1'),
    'mesinha': (0.56, 0.56, 0.44, 'kit_mesinha'),
    'mesa_kids': (0.72, 0.72, 0.50, 'kit_mesa_kids'),
    'trocador': (0.92, 0.54, 0.87, 'kit_trocador'),
    'bancada': (1.26, 0.54, 0.88, 'kit_bancada'),
    'bancada_curta': (0.86, 0.54, 0.88, 'kit_bancada_curta'),
}

ROOMS = [
    dict(name='CONSULT. INDIF. 01', floor='terreo', x0=17.95, x1=21.35, z0=13.86, z1=17.08, kind='consultorio'),
    dict(name='CONSULT. INDIF. 02', floor='terreo', x0=21.46, x1=24.85, z0=13.86, z1=17.08, kind='consultorio'),
    dict(name='CONSULT. INDIF. 03', floor='terreo', x0=24.96, x1=28.35, z0=13.86, z1=17.08, kind='consultorio'),
    dict(name='CONSULT. UROLOGIA / GINECOLOGIA', floor='terreo', x0=28.47, x1=32.55, z0=13.87, z1=17.08, kind='consultorio'),
    dict(name='TESTE ERGOMÉTRICO', floor='terreo', x0=17.96, x1=20.94, z0=8.11, z1=12.16, kind='exame'),
    dict(name='VESTIÁRIO', floor='terreo', x0=21.05, x1=22.55, z0=8.11, z1=9.98, kind='vestiario'),
    dict(name='ULTRASSONOGRAFIA', floor='terreo', x0=22.65, x1=25.04, z0=8.11, z1=12.10, kind='exame'),
    dict(name='SALA DE PROCEDIMENTOS', floor='terreo', x0=25.17, x1=28.05, z0=8.11, z1=12.10, kind='exame'),
    dict(name='CONSULT. INDIF. 04', floor='terreo', x0=29.75, x1=32.55, z0=7.94, z1=12.10, kind='consultorio'),
    dict(name='SALA DE UTILIDADES', floor='terreo', x0=29.73, x1=32.55, z0=5.76, z1=7.82, kind='utilidades'),
    dict(name='CONSULT. INDIF. 05', floor='terreo', x0=29.75, x1=32.55, z0=3.45, z1=5.62, kind='consultorio'),
    dict(name='T.I.', floor='terreo', x0=23.45, x1=24.45, z0=5.98, z1=8.00, kind='ti'),
    dict(name='I.S. NORTE', floor='terreo', x0=30.96, x1=32.55, z0=12.21, z1=13.70, kind='wc'),
    dict(name='I.S. CENTRO', floor='terreo', x0=21.05, x1=22.54, z0=11.19, z1=12.11, kind='wc'),
    dict(name='I.S.M. FUNC.', floor='terreo', x0=25.76, x1=26.85, z0=6.01, z1=8.00, kind='wc'),
    dict(name='I.S.F. FUNC.', floor='terreo', x0=26.95, x1=28.05, z0=5.99, z1=8.00, kind='wc'),
    dict(name='I.S. P.C.D. PAC.', floor='terreo', x0=22.88, x1=24.45, z0=1.95, z1=5.90, kind='wc'),
    dict(name='I.S.F. PAC.', floor='terreo', x0=25.47, x1=26.34, z0=0.82, z1=4.44, kind='wc'),
    dict(name='I.S.M. PAC.', floor='terreo', x0=27.38, x1=28.35, z0=2.04, z1=4.36, kind='wc'),
    dict(name='INFUSÃO', floor='terreo', x0=28.46, x1=30.70, z0=0.61, z1=3.28, kind='infusao'),
    # recepção / esperas: subconjuntos seguros (fachada x>=14.55, sem parede no interior, porta de entrada livre)
    dict(name='RECEPÇÃO / ESPERA', floor='terreo', x0=14.75, x1=17.40, z0=5.35, z1=7.40, kind='recepcao',
         note='subconjunto seguro ao norte da porta de entrada; o vão do hall é maior (~32 m²) e não fecha com paredes exclusivas'),
    dict(name='ESPERA SUL', floor='terreo', x0=14.75, x1=17.40, z0=0.45, z1=3.80, kind='espera',
         note='subconjunto seguro ao sul da porta de entrada (fachada oeste confirmada em x=14,55)'),
    dict(name='ESPERA NORTE', floor='terreo', x0=17.90, x1=21.20, z0=6.90, z1=7.95, kind='espera_faixa',
         note='faixa junto à parede sul do bloco de exames; o rótulo cai num corredor aberto, por isso não se usa o retângulo cheio'),
    dict(name='CONSULT. PEDIATRIA 01', floor='pav2', x0=14.55, x1=18.20, z0=6.06, z1=9.80, kind='consultorio'),
    dict(name='CONSULT. PEDIATRIA 02', floor='pav2', x0=18.31, x1=21.70, z0=6.06, z1=9.80, kind='consultorio'),
    dict(name='CONSULT. INDIF. 06', floor='pav2', x0=21.80, x1=25.21, z0=6.10, z1=9.80, kind='consultorio'),
    dict(name='CONSULT. PEDIATRIA 03', floor='pav2', x0=14.55, x1=17.80, z0=0.20, z1=4.04, kind='consultorio'),
    dict(name='I.S. FEM / FRALDÁRIO', floor='pav2', x0=14.55, x1=16.55, z0=4.16, z1=5.95, kind='wc_fraldario'),
    dict(name='I.S. MASC.', floor='pav2', x0=16.55, x1=17.86, z0=4.16, z1=5.95, kind='wc'),
    dict(name='ESPERA', floor='pav2', x0=21.10, x1=24.70, z0=3.25, z1=5.60, kind='espera',
         note='subconjunto seguro sob os consultórios, a oeste da porta do terraço; área oficial 27,08 m² não fecha em retângulo exclusivo'),
    dict(name='ESPAÇO KIDS', floor='pav2', x0=22.75, x1=24.75, z0=0.75, z1=2.45, kind='kids',
         note='retângulo de 3,4 m² junto ao rótulo, sem parede no interior (sem divisão fechada com a espera)'),
]

SKIPPED = [
    dict(name='CIRCULAÇÃO', floor='terreo', reason='circulação / passagem, sem móvel'),
    dict(name='GR.B. RESÍD.', floor='terreo', reason='depósito de resíduos (1,8 m²), não é ambiente de uso com móvel'),
    dict(name='ELEVADOR', floor='terreo', reason='núcleo de circulação, sem móvel'),
    dict(name='ESCADA', floor='terreo', reason='núcleo de circulação, sem móvel'),
    dict(name='TERRAÇO DESCOBERTO', floor='pav2', reason='área descoberta, sem móvel de interior'),
    dict(name='SUBSOLO 1', floor='ss1', reason='garagem / vagas, sem móvel'),
    dict(name='SUBSOLO 2', floor='ss2', reason='garagem / vagas, sem móvel'),
    dict(name='sala do gerador (SS1)', floor='ss1', reason='área técnica, não é mobiliário de ambiente de uso'),
]

EXTRA_DOORS = {
    'terreo': [
        dict(x0=14.35, x1=14.55, z0=3.96, z1=5.21),
        dict(x0=17.75, x1=17.95, z0=12.33, z1=13.59),
    ],
    'pav2': [
        dict(x0=25.21, x1=25.41, z0=4.74, z1=5.80),
    ],
}

# dir: 0 = frente para +Z planta (norte), 90 = leste, 180 = sul, 270 = oeste
# Frente do modelo (+Y blender) aponta para -Z three = +Z planta quando dir=0.

def all_doors(fl):
    doors = [dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']) for d in PL[fl]['doors']]
    doors += list(EXTRA_DOORS.get(fl, []))
    for d in PREP[fl]['doors']:
        if not any(abs(e['x0']-d['x0'])<0.05 and abs(e['z0']-d['z0'])<0.05 for e in doors):
            doors.append(dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']))
    return doors

def overlap(a, b):
    return not (a[2] <= b[0] + 1e-6 or a[0] >= b[2] - 1e-6 or a[3] <= b[1] + 1e-6 or a[1] >= b[3] - 1e-6)

def _aabb_overlap(a, b, minlen=0.04):
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oz = min(a[3], b[3]) - max(a[1], b[1])
    return ox >= minlen and oz >= minlen

def _room_box(r):
    return (r['x0'], r['z0'], r['x1'], r['z1'])

def _door_on_shared_wall(room, d):
    """Ignora porta que na verdade pertence ao cômodo vizinho (mesma parede)."""
    rb = _room_box(room)
    db = (d['x0'], d['z0'], d['x1'], d['z1'])
    for other in ROOMS:
        if other is room or other['floor'] != room['floor']:
            continue
        if _aabb_overlap(db, _room_box(other), 0.02) and not _aabb_overlap(db, rb, 0.02):
            return True
    return False

def doors_of(room, doors, tol=0.15):
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    out = []
    for d in doors:
        if d['x1'] < x0-tol or d['x0'] > x1+tol or d['z1'] < z0-tol or d['z0'] > z1+tol:
            continue
        if _door_on_shared_wall(room, d):
            continue
        cx, cz = (d['x0']+d['x1'])/2, (d['z0']+d['z1'])/2
        vert = (d['z1']-d['z0']) >= (d['x1']-d['x0'])
        if vert and (abs(cx-x0) <= tol or abs(cx-x1) <= tol) and d['z1'] > z0-0.05 and d['z0'] < z1+0.05:
            out.append(d)
        elif (not vert) and (abs(cz-z0) <= tol or abs(cz-z1) <= tol) and d['x1'] > x0-0.05 and d['x0'] < x1+0.05:
            out.append(d)
    return out

def door_zones(room, doors):
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    zones, sides = [], []
    for d in doors:
        vert = (d['z1']-d['z0']) >= (d['x1']-d['x0'])
        if vert:
            cx = (d['x0']+d['x1'])/2
            za, zb = min(d['z0'], d['z1'])-0.08, max(d['z0'], d['z1'])+0.08
            if abs(cx-x0) <= abs(cx-x1):
                zones.append((x0, za, x0+DOOR_CLEAR, zb)); sides.append('w')
            else:
                zones.append((x1-DOOR_CLEAR, za, x1, zb)); sides.append('e')
        else:
            cz = (d['z0']+d['z1'])/2
            xa, xb = min(d['x0'], d['x1'])-0.08, max(d['x0'], d['x1'])+0.08
            if abs(cz-z0) <= abs(cz-z1):
                zones.append((xa, z0, xb, z0+DOOR_CLEAR)); sides.append('s')
            else:
                zones.append((xa, z1-DOOR_CLEAR, xb, z1)); sides.append('n')
    return zones, sides

def box_ok(b, room, zones, existing, margin=WALL, ignore_zone=False):
    x0,z0,x1,z1 = b
    if x0 < room['x0']+margin-1e-6 or x1 > room['x1']-margin+1e-6: return False
    if z0 < room['z0']+margin-1e-6 or z1 > room['z1']-margin+1e-6: return False
    if x1-x0 < 0.04 or z1-z0 < 0.04: return False
    if not ignore_zone:
        for z in zones:
            if overlap(b, z): return False
    for e in existing:
        if overlap(b, e['xz']): return False
    return True

def try_place(cx, cz, sx, sz, room, zones, existing, margin=WALL, ignore_zone=False):
    b = (cx-sx/2, cz-sz/2, cx+sx/2, cz+sz/2)
    if box_ok(b, room, zones, existing, margin, ignore_zone):
        return b
    return None

def plan_size(kind, direc):
    sx, sz, sy, kit = KIT[kind]
    if direc % 180 == 90:
        return sz, sx, sy, kit
    return sx, sz, sy, kit

def dir_for_wall(wall):
    # costas na parede, frente para o ambiente
    return {'n': 180, 's': 0, 'w': 90, 'e': 270}[wall]

def against_wall(room, sx, sz, wall, zones, existing, margin=WALL, offset=None, ignore_zone=False):
    """offset = distância da parede até a borda próxima da peça (default = margin)."""
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    off = margin if offset is None else offset
    mid_x, mid_z = (x0+x1)/2, (z0+z1)/2
    slides = [0, 0.35, -0.35, 0.7, -0.7, 1.05, -1.05, 1.4, -1.4, 1.75, -1.75, 2.1, -2.1]
    if wall == 'n':
        cz = z1 - off - sz/2
        for o in slides:
            b = try_place(mid_x+o, cz, sx, sz, room, zones, existing, margin, ignore_zone)
            if b: return b
    if wall == 's':
        cz = z0 + off + sz/2
        for o in slides:
            b = try_place(mid_x+o, cz, sx, sz, room, zones, existing, margin, ignore_zone)
            if b: return b
    if wall == 'w':
        cx = x0 + off + sx/2
        for o in slides:
            b = try_place(cx, mid_z+o, sx, sz, room, zones, existing, margin, ignore_zone)
            if b: return b
    if wall == 'e':
        cx = x1 - off - sx/2
        for o in slides:
            b = try_place(cx, mid_z+o, sx, sz, room, zones, existing, margin, ignore_zone)
            if b: return b
    return None

def first_wall(room, sx, sz, order, zones, existing, margin=WALL, offset=None, ignore_zone=False):
    for w in order:
        b = against_wall(room, sx, sz, w, zones, existing, margin, offset, ignore_zone)
        if b: return b, w
    return None, None

def opposite(sides):
    opp = {'n':'s','s':'n','e':'w','w':'e'}
    order = []
    for s in sides:
        if opp[s] not in order: order.append(opp[s])
    for s in 'nsew':
        if s not in order: order.append(s)
    return order or list('nsew')

QUADRO_N = [0]

def add(pieces, room, kind, xz, direc, kit=None, collide=True):
    sx0, sz0, sy, kit0 = KIT[kind] if kind in KIT else (xz[2]-xz[0], xz[3]-xz[1], 1.0, kind)
    kit_name = kit or kit0
    if kind == 'quadro':
        kit_name = f"kit_quadro{(QUADRO_N[0] % 3) + 1}"
        QUADRO_N[0] += 1
    x0,z0,x1,z1 = xz
    pieces.append(dict(
        room=room['name'], floor=room['floor'], kind=kind, kit=kit_name,
        x=round((x0+x1)/2, 3), z=round((z0+z1)/2, 3),
        sx=round(x1-x0, 3), sz=round(z1-z0, 3),
        y0=0.0, sy=round(sy, 3),
        dir=int(direc), collide=collide,
        xz=[round(v,3) for v in xz],
    ))

def inward(wall, cx, cz, dist):
    if wall=='n': return cx, cz-dist
    if wall=='s': return cx, cz+dist
    if wall=='w': return cx+dist, cz
    if wall=='e': return cx-dist, cz
    return cx, cz

def layout(room, doors):
    zones, sides = door_zones(room, doors_of(room, doors))
    pieces, existing = [], []
    kind = room['kind']
    order = opposite(sides)
    # walls without doors first for art / cabinets
    no_door = [w for w in 'nsew' if w not in sides] or list(order)

    def put(kind, walls=None, margin=WALL, offset=None, direc=None, collide=True, ignore_zone=False):
        d0 = direc
        # try each wall with matching footprint
        walls = walls or order
        for w in walls:
            d = d0 if d0 is not None else dir_for_wall(w)
            sx, sz, sy, kit = plan_size(kind, d)
            b = against_wall(room, sx, sz, w, zones, existing, margin, offset, ignore_zone)
            if b:
                existing.append(dict(xz=b))
                add(pieces, room, kind, b, d, kit, collide)
                return b, w, d
        return None

    def put_at(kind, cx, cz, direc, margin=WALL, collide=True):
        sx, sz, sy, kit = plan_size(kind, direc)
        b = try_place(cx, cz, sx, sz, room, zones, existing, margin)
        if b:
            existing.append(dict(xz=b))
            add(pieces, room, kind, b, direc, kit, collide)
            return b
        return None

    if kind == 'consultorio':
        # mesa recuada da parede (~0,70 m) para a cadeira do médico
        desk = put('mesa', walls=order, margin=WALL, offset=0.78)
        if not desk:
            desk = put('mesa', walls=order, margin=WALL, offset=0.62)
        if not desk:
            return [], 'não coube a mesa com folga das paredes e 1 m na frente da porta'
        bx, wall, ddir = desk
        cx, cz = (bx[0]+bx[2])/2, (bx[1]+bx[3])/2
        # cadeira do médico: entre a mesa e a parede, de frente para a mesa (mesmo dir da mesa: usuário olha para +Y local... 
        # mesa com costas na parede: dir_for_wall, usuário está do lado da parede e olha para o ambiente = mesmo dir
        # na verdade o médico senta no lado -Y (costas), olhando para +Y (frente). Costas na parede => mesmo dir da mesa.
        # médico: entre mesa e parede (0,38 meio da mesa + 0,10 folga + 0,26 meio da cadeira)
        mx, mz = inward(wall, cx, cz, -(0.38+0.10+0.26))
        ch = put_at('cadeira_braco', mx, mz, ddir, margin=0.08)
        if not ch:
            ch = put_at('cadeira', mx, mz, ddir, margin=0.08)
        # cadeira do paciente: à frente ou ao lado da mesa
        vdir = (ddir+180)%360
        vis = None
        for dist in (0.90, 0.80, 1.05, 0.70):
            vx, vz = inward(wall, cx, cz, dist)
            vis = put_at('cadeira', vx, vz, vdir, margin=0.10)
            if vis: break
            sides = (0.40, -0.40, 0.55, -0.55, 0.75, -0.75, 0.95, -0.95)
            for side in sides:
                if wall in 'ns':
                    vis = put_at('cadeira', vx+side, vz, vdir, margin=0.08)
                else:
                    vis = put_at('cadeira', vx, vz+side, vdir, margin=0.08)
                if vis: break
            if vis: break
        # último recurso: qualquer canto livre
        if not vis:
            rx, rz = (room['x0']+room['x1'])/2, (room['z0']+room['z1'])/2
            for dx,dz in ((0.6,0.6),(-0.6,0.6),(0.6,-0.6),(-0.6,-0.6),(0.9,0.3),(-0.9,0.3),(0.9,-0.3),(-0.9,-0.3),(0,0.9),(0,-0.9),(0.9,0),(-0.9,0)):
                vis = put_at('cadeira', rx+dx, rz+dz, vdir, margin=0.08)
                if vis: break
        # maca na parede oposta ou restante
        rest = [w for w in opposite([wall]) if w != wall]
        put('maca', walls=rest, margin=0.16, offset=0.16)
        put('armario_baixo', walls=no_door or rest, margin=0.14, offset=0.14)
        put('quadro', walls=no_door or order, margin=0.02, offset=0.02, collide=False, ignore_zone=False)
        put('planta', walls=no_door, margin=0.12, offset=0.12)
        if not pieces:
            return [], 'falha inesperada no consultório'
        return pieces, None

    if kind == 'exame':
        if not put('maca', walls=order, margin=0.16, offset=0.16):
            return [], 'não coube a maca'
        put('armario_baixo', walls=order, margin=0.14)
        put('cadeira', walls=order, margin=0.12)
        put('bancada_curta', walls=no_door or order, margin=0.14)
        put('quadro', walls=no_door or order, margin=0.02, offset=0.02, collide=False)
        return pieces, None

    if kind == 'vestiario':
        if not put('banco_curto', walls=order, margin=0.12):
            put('banco', walls=order, margin=0.12)
        put('armario_baixo', walls=order, margin=0.12)
        return pieces, None

    if kind == 'utilidades':
        put('bancada', walls=order, margin=0.14)
        put('armario', walls=order, margin=0.14)
        return pieces, None

    if kind == 'ti':
        # estreito (~1 m)
        if not put('bancada_curta', walls=order, margin=0.08, offset=0.08):
            return [], 'T.I. estreito demais para a bancada'
        return pieces, None

    if kind in ('wc', 'wc_fraldario'):
        if not put('vaso', walls=order, margin=0.10, offset=0.10):
            return [], 'não coube o vaso com folga e faixa da porta'
        # lavatório numa parede restante
        rest = [w for w in 'nsew' if True]
        lav = put('lavatorio', walls=order, margin=0.08, offset=0.08)
        if lav:
            # espelho na mesma parede, no mesmo centro x/z deslocado para a parede
            bx, wall, ddir = lav
            sx, sz, sy, kit = plan_size('espelho', ddir)
            # encosta o espelho na mesma parede, centrado no lavatório
            cx, cz = (bx[0]+bx[2])/2, (bx[1]+bx[3])/2
            # coloca o espelho mais perto da parede (atrás da cuba)
            if wall=='n':
                b=(cx-sx/2, room['z1']-0.02-sz, cx+sx/2, room['z1']-0.02)
            elif wall=='s':
                b=(cx-sx/2, room['z0']+0.02, cx+sx/2, room['z0']+0.02+sz)
            elif wall=='w':
                b=(room['x0']+0.02, cz-sz/2, room['x0']+0.02+sx, cz+sz/2)
            else:
                b=(room['x1']-0.02-sx, cz-sz/2, room['x1']-0.02, cz+sz/2)
            # espelho pode sobrepor a projeção do lavatório (está acima)
            add(pieces, room, 'espelho', b, ddir, collide=False)
        if kind == 'wc_fraldario':
            put('trocador', walls=order, margin=0.08, offset=0.08)
        return pieces, None

    if kind == 'infusao':
        n = 0
        for w in order:
            if put('poltrona', walls=[w], margin=0.14, offset=0.16):
                n += 1
            if n >= 2:
                break
        if n == 0:
            return [], 'não coube a poltrona de infusão'
        put('mesinha', walls=order, margin=0.14)
        put('armario_baixo', walls=order, margin=0.14)
        put('planta', walls=list('nsew'), margin=0.12)
        put('quadro', walls=no_door or order, margin=0.02, offset=0.02, collide=False)
        return pieces, None

    if kind == 'recepcao':
        # balcão no fundo (norte), frente para a porta de entrada (sul)
        if not put('balcao', walls=['n'], margin=0.12, offset=0.40, direc=180):
            if not put('balcao', walls=['n','s'], margin=0.10, offset=0.30):
                return [], 'não coube o balcão de recepção no subconjunto seguro'
        put('planta', walls=['w','e','s'], margin=0.12)
        put('quadro', walls=['e','w'], margin=0.02, offset=0.02, collide=False)
        return pieces, None

    if kind == 'espera':
        sofa = put('sofa', walls=order, margin=0.14, offset=0.14)
        if not sofa:
            sofa = put('sofa_2', walls=order, margin=0.14, offset=0.14)
        if not sofa:
            put('banco', walls=order, margin=0.12)
        # cadeiras / banco na parede restante
        put('banco_curto', walls=order, margin=0.12)
        put('cadeira', walls=order, margin=0.12)
        put('cadeira', walls=order, margin=0.12)
        # mesa de centro à frente do sofá, se couber
        if sofa:
            bx, wall, ddir = sofa
            cx, cz = inward(wall, (bx[0]+bx[2])/2, (bx[1]+bx[3])/2, 0.85)
            put_at('mesinha', cx, cz, 0, margin=0.12)
        put('planta', walls=list('nsew'), margin=0.12)
        put('planta', walls=list('nsew'), margin=0.12)
        put('quadro', walls=no_door or order, margin=0.02, offset=0.02, collide=False)
        return pieces, None

    if kind == 'espera_faixa':
        # só uma faixa junto à parede norte (exames)
        if not put('banco', walls=['n'], margin=0.08, offset=0.10, direc=180):
            if not put('banco_curto', walls=['n'], margin=0.08, offset=0.10, direc=180):
                return [], 'faixa estreita demais para o banco'
        put('planta', walls=['n','w','e'], margin=0.08, offset=0.08)
        return pieces, None

    if kind == 'kids':
        # mesa no centro, cadeiras ao redor
        rx, rz = (room['x0']+room['x1'])/2, (room['z0']+room['z1'])/2
        if not put_at('mesa_kids', rx, rz, 0, margin=0.10):
            return [], 'não coube a mesa infantil no retângulo confirmado'
        for dx, dz, d in ((0, 0.55, 180), (0, -0.55, 0)):
            put_at('cadeira_kids', rx+dx, rz+dz, d, margin=0.08)
        put('planta', walls=list('nsew'), margin=0.10)
        return pieces, None

    return [], f'tipo desconhecido: {kind}'

def floor_mat(kind):
    if kind in ('wc', 'wc_fraldario'):
        return 'ceramic'
    if kind in ('espera', 'espera_faixa', 'kids', 'infusao', 'vestiario'):
        return 'vinyl'
    return 'porcelain'  # recepção, consultórios, exames, utilidades, ti

def validate(pieces, room, zones):
    errs = []
    for i, p in enumerate(pieces):
        b = tuple(p['xz'])
        # hung items may sit in the wall margin
        hung = p['kind'] in ('quadro', 'espelho')
        m = 0.005 if hung else WALL-0.02
        if not hung and (b[0] < room['x0']-1e-6 or b[2] > room['x1']+1e-6 or b[1] < room['z0']-1e-6 or b[3] > room['z1']+1e-6):
            errs.append(f"{p['kind']} fora do ambiente")
        if p.get('collide', True):
            for z in zones:
                if overlap(b, z):
                    errs.append(f"{p['kind']} na faixa da porta")
        for j, q in enumerate(pieces):
            if j<=i: continue
            if p['kind'] in ('quadro','espelho') or q['kind'] in ('quadro','espelho'):
                continue
            if overlap(b, tuple(q['xz'])):
                errs.append(f"{p['kind']} sobrepõe {q['kind']}")
    return errs

def main():
    doors_by = {fl: all_doors(fl) for fl in ('terreo','pav2')}
    all_pieces, furnished, failed, floors, lights = [], [], [], [], []
    for room in ROOMS:
        doors = doors_by[room['floor']]
        zones, _ = door_zones(room, doors_of(room, doors))
        pcs, err = layout(room, doors)
        errs = validate(pcs, room, zones) if pcs else []
        if err or errs:
            failed.append(dict(name=room['name'], floor=room['floor'], reason=err or '; '.join(errs), n=len(pcs)))
            if errs and pcs:
                print('VALIDAÇÃO', room['name'], errs)
        if pcs and not errs:
            furnished.append(dict(name=room['name'], floor=room['floor'], kind=room['kind'],
                                  x0=room['x0'], x1=room['x1'], z0=room['z0'], z1=room['z1'],
                                  items=[p['kind'] for p in pcs], note=room.get('note')))
            all_pieces.extend(pcs)
        elif pcs and errs:
            # still include if only minor? No, fix instead. If only quadro in door zone, drop quadro.
            drop = set()
            for e in errs:
                if 'quadro' in e and 'porta' in e:
                    drop.add('quadro')
            pcs2 = [p for p in pcs if p['kind'] not in drop]
            errs2 = validate(pcs2, room, zones)
            if not errs2 and pcs2:
                furnished.append(dict(name=room['name'], floor=room['floor'], kind=room['kind'],
                                      x0=room['x0'], x1=room['x1'], z0=room['z0'], z1=room['z1'],
                                      items=[p['kind'] for p in pcs2], note=room.get('note')))
                all_pieces.extend(pcs2)
                failed[:] = [f for f in failed if not (f['name']==room['name'] and f['floor']==room['floor'])]
            else:
                print('ainda com erro', room['name'], errs2)
        # floors + lights even if furniture failed, if we have a confirmed rect
        floors.append(dict(
            name=room['name'], floor=room['floor'], kind=room['kind'],
            x0=room['x0'], x1=room['x1'], z0=room['z0'], z1=room['z1'],
            mat=floor_mat(room['kind']),
        ))
        cx, cz = (room['x0']+room['x1'])/2, (room['z0']+room['z1'])/2
        area = (room['x1']-room['x0'])*(room['z1']-room['z0'])
        lights.append(dict(
            name=room['name'], floor=room['floor'],
            x=round(cx,3), z=round(cz,3),
            y=round(YFL[room['floor']]+2.25, 3),
            intensity=round(4.0 + min(4.0, area*0.08), 2),
            distance=round(max(4.0, min(8.0, max(room['x1']-room['x0'], room['z1']-room['z0'])*1.4)), 2),
            color='#fff4e8',
        ))

    # maps
    for fl in ('terreo','pav2'):
        rs = [r for r in ROOMS if r['floor']==fl]
        x0,x1 = min(r['x0'] for r in rs)-0.5, max(r['x1'] for r in rs)+0.5
        z0,z1 = min(r['z0'] for r in rs)-0.5, max(r['z1'] for r in rs)+0.5
        sc = 28
        img = Image.new('RGB', (int((x1-x0)*sc)+8, int((z1-z0)*sc)+8), (248,247,243))
        dr = ImageDraw.Draw(img)
        def xy(x,z):
            return (int((x-x0)*sc)+4, int((z1-z)*sc)+4)
        for w in PL[fl]['walls']:
            try: dr.polygon([xy(*p) for p in w['o']], fill=(70,70,70), outline=(30,30,30))
            except Exception: pass
        for r in rs:
            dr.rectangle([xy(r['x0'],r['z1']), xy(r['x1'],r['z0'])], outline=(30,90,160), width=2)
        cols = {
            'mesa':(120,90,60),'cadeira':(70,90,100),'cadeira_braco':(60,80,90),'cadeira_kids':(80,110,90),
            'maca':(200,190,170),'armario':(90,95,100),'armario_baixo':(90,95,100),'banco':(100,90,80),
            'banco_curto':(100,90,80),'vaso':(230,230,225),'lavatorio':(220,220,215),'espelho':(180,200,210),
            'poltrona':(90,70,60),'mesinha':(130,110,80),'bancada':(90,95,100),'bancada_curta':(90,95,100),
            'balcao':(110,85,55),'sofa':(80,95,100),'sofa_2':(80,95,100),'planta':(50,110,60),
            'quadro':(140,130,100),'mesa_kids':(150,120,70),'trocador':(140,120,90),
        }
        for p in all_pieces:
            if p['floor']!=fl: continue
            a=p['xz']; col=cols.get(p['kind'],(80,80,80))
            dr.rectangle([xy(a[0],a[3]), xy(a[2],a[1])], fill=col, outline=(20,20,20))
        out = ROOT/'prints/passeio'/f'mapa-moveis-v3-{fl}.png'
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out)
        print('wrote', out)

    data = dict(
        rooms=furnished, failed=failed, skipped=SKIPPED, pieces=all_pieces,
        floors=floors, lights=lights,
        wall_margin=WALL, door_clear=DOOR_CLEAR,
        credits=[
            dict(item='Modelos de móveis', license='originais desta amostra', source='modelados no Blender 4.2 com proporções reais'),
            dict(item='Wood051, WoodFloor051, Planks012, Tiles107, Tiles099, Metal032', license='CC0 1.0', source='https://ambientcg.com', author='ambientCG'),
            dict(item='Tecido, couro e quadros', license='CC0 (gerados para esta amostra)', source='texturas procedurais próprias'),
        ],
    )
    (HERE/'moveis.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(f"\n{len(furnished)} ambientes mobiliados, {len(failed)} com problema, {len(all_pieces)} peças")
    from collections import Counter
    print('peças:', dict(Counter(p['kind'] for p in all_pieces)))
    if failed:
        print('FALHAS:')
        for f in failed:
            print(' -', f)

if __name__ == '__main__':
    main()
