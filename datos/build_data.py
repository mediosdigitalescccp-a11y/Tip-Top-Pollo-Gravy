# Genera datos.js para el dashboard Tip-Top · Pollo Entero sabor Gravy.
# Fuente: hoja "Data TT - Pollo Gravy 2026" (Dataslayer). Volcados crudos (JSON de get_values) en la carpeta del argumento:
#   meta.json  -> Data_META_LANZ_Ads!A1:EO2000
#   yt.json    -> Data_GA_LANZ_VIDEO_Ads!A1:AG1000
#   gdn.json   -> Data_GA_LANZ_DISPLAY_Ads!A1:AF1000
# Uso: python3 datos/build_data.py /ruta/a/volcados
import json, os, sys, collections

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'datos.js')
L = lambda f: json.load(open(os.path.join(SRC, f)))['values']
g = lambda r, i: r[i].strip() if i < len(r) and isinstance(r[i], str) else ''
N = lambda x: float(str(x).replace(',', '').replace('$', '').replace('%', '') or 0)
I = lambda x: int(round(N(x)))
col = lambda V, i: [r for r in V[1:] if g(r, i)]

DEPTOS = ['Managua', 'León', 'Chinandega', 'Masaya', 'Matagalpa', 'Estelí', 'Granada', 'Carazo', 'Rivas', 'Jinotega', 'Nueva Segovia',
          'Chontales', 'Boaco', 'Madriz', 'Río San Juan', 'RACCN', 'RACCS']
REG = {'Leon': 'León', 'Esteli': 'Estelí', 'Rio San Juan': 'Río San Juan',
       'North Caribbean Coast Autonomous Region': 'RACCN', 'South Caribbean Coast Autonomous Region': 'RACCS',
       'Región Autónoma del Atlántico Norte': 'RACCN', 'Región Autónoma del Atlántico Sur': 'RACCS'}
def reg(x):
    x = x.replace(' Department', '').strip()
    return REG.get(x, x)
GEN = {'female': 'Mujeres', 'male': 'Hombres', 'unknown': 'Sin dato', 'FEMALE': 'Mujeres', 'MALE': 'Hombres', 'UNDETERMINED': 'Sin dato'}
def age(x):
    x = x.replace('_', '-')
    return {'65-UP': '65+', 'UNDETERMINED': 'Sin dato', 'Unknown': 'Sin dato'}.get(x, x)

def dem(V, gi, ai, ri, nv):
    """Género, edad y región. nv = cantidad de métricas por fila (2: [principal, secundaria])."""
    def blk(i, f, solo_ni=False):
        out = collections.OrderedDict()
        for r in col(V, i):
            k = f(g(r, i))
            if solo_ni and k not in DEPTOS: continue
            v = [I(g(r, i + 1 + j)) for j in range(nv)]
            out[k] = [a + b for a, b in zip(out.get(k, [0] * nv), v)]
        return [[k] + v for k, v in out.items()]
    return dict(genero=blk(gi, lambda x: GEN.get(x, x)), edad=sorted(blk(ai, age), key=lambda r: (r[0] == 'Sin dato', r[0])),
                region=sorted(blk(ri, reg, True), key=lambda r: -r[1]))

# ---------------- Meta ----------------
m = L('meta.json')
OBJ = lambda c: 'Alcance' if '_RCH_' in c else 'Interacción'
PLAT = lambda c: 'Instagram' if '_IG_' in c else 'Facebook'
meta_d = []
for r in col(m, 1):
    c = g(r, 2)
    meta_d.append(dict(f=g(r, 1), camp=c, obj=OBJ(c), plat=PLAT(c), alc=I(g(r, 3)), imp=I(g(r, 4)), inter=I(g(r, 5)), repro=I(g(r, 7)),
                       costo=round(N(g(r, 8)), 2), thru=I(g(r, 10)), ctr=N(g(r, 11))))
meta_d.sort(key=lambda x: (x['f'], x['camp']))
res = lambda s: dict(alcance=I(g(m[1], s + 13)), frec=N(g(m[1], s + 11)), cpm=N(g(m[1], s + 12)))
meta_res = dict(total=res(1), Alcance=res(39), Interacción=res(77))

def creativos(s, obj):
    """Por anuncio y plataforma. alc = alcance del día más alto (el alcance diario no se suma)."""
    t = collections.OrderedDict()
    for r in col(m, s):
        k = (g(r, s + 2), g(r, s + 3))
        x = t.setdefault(k, dict(anuncio=k[0].strip(), ubic=k[1], alc=0, imp=0, inter=0, dias=set(), url=''))
        x['alc'] = max(x['alc'], I(g(r, s + 4))); x['imp'] += I(g(r, s + 5)); x['inter'] += I(g(r, s + 6)); x['dias'].add(g(r, s))
        if not x['url'] and g(r, s + 1): x['url'] = g(r, s + 1)
    out = []
    for x in t.values():
        if not x['imp'] and not x['inter']: continue
        d = sorted(x.pop('dias')); x.update(obj=obj, desde=d[0], hasta=d[-1]); out.append(x)
    return out
meta_cre = creativos(17, 'Global') + creativos(55, 'Alcance') + creativos(93, 'Interacción')
# Imágenes guardadas en img/cre (los enlaces de Facebook vencen). Mismo nombre con distinta pieza = tarjetas separadas;
# mismo diseño en otro tamaño o recorte se unifica en una sola imagen.
IMGMAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'imgmap.json')))
CANON = {'PPL_NUEVO_POLLO_ENTERO': 'img/cre/c01a1aea90a2.jpg', 'CARRUSEL_SORPRENDE_A_TU_FAMILIA': 'img/cre/afcca5c91a5b.jpg',
         'BOOST_HACE_DE_TU_CENA': 'img/cre/309655b79ffb.jpg', 'VID_DESCURBE_NUEVO_POLLO': 'img/cre/123461ad2a4a.jpg'}
_first = {}
for x in meta_cre:
    loc = IMGMAP.get(x['url'], '')
    x['img'] = CANON.get(x['anuncio'], loc)
    if x['img']: _first.setdefault(x['anuncio'], x['img'])
for x in meta_cre:
    if not x['img']: x['img'] = _first.get(x['anuncio'], '')
for x in []: pass
meta_dem = dict(total=dem(m, 26, 30, 34, 2), Alcance=dem(m, 64, 68, 72, 2), Interacción=dem(m, 102, 106, 110, 2))

# ---------------- YouTube ----------------
y = L('yt.json')
yt_d = sorted([dict(f=g(r, 1), camp=g(r, 2), uu=I(g(r, 3)), imp=I(g(r, 4)), views=I(g(r, 5)), costo=round(N(g(r, 7)), 2), clics=I(g(r, 8)))
               for r in col(y, 1)], key=lambda x: x['f'])
yt_res = dict(alcance=I(g(y[1], 11)), frec=N(g(y[1], 9)), cpm=N(g(y[1], 10)))
vt = collections.OrderedDict()
for r in col(y, 14):
    v = vt.setdefault(g(r, 16), dict(id=g(r, 16), views=0, imp=0, costo=0.0, dias=set()))
    v['views'] += I(g(r, 17)); v['imp'] += I(g(r, 19)); v['costo'] += I(g(r, 17)) * N(g(r, 18)); v['dias'].add(g(r, 14))
yt_vd = sorted([[g(r,14), g(r,16), I(g(r,17)), I(g(r,19)), round(I(g(r,17))*N(g(r,18)),2)] for r in col(y,14)])
# Títulos tal como aparecen en el canal de YouTube (Pollo Tip-Top)
YT_TITULOS = {'6omKnbuT1eo': 'Que bien sabe la Navidad', 'U2xlBwKhSPg': 'Nuevo sabor',
              '03FzfMuatpI': 'Hack para ser el mejor chef esta temporada', 'np9cANWkb94': 'NUEVO POLLO ENTERO SABOR GRAVY I TIP-TOP🎄',
              'heQiAqr_VrA': 'La Navidad sabe al Nuevo Pollo Entero Tip-Top Sabor Gravy 🎄', 'm2OUqInz2uU': 'Nuevo Pollo Entero Sabor Gravy🎄',
              'wQ1AJD9twko': '¡Qué bien sabe la Navidad con Pollo Tip-Top!🎄'}
yt_vid = []
for v in vt.values():
    d = sorted(v.pop('dias')); v.update(costo=round(v['costo'], 2), desde=d[0], hasta=d[-1], titulo=YT_TITULOS.get(v['id'], 'Video ' + v['id'])); yt_vid.append(v)
yt_vid.sort(key=lambda v: -v['views'])
yt_dem = dem(y, 22, 26, 30, 2)

# ---------------- Display ----------------
d = L('gdn.json')
gdn_d = sorted([dict(f=g(r, 1), camp=g(r, 2), uu=I(g(r, 3)), imp=I(g(r, 4)), costo=round(N(g(r, 5)), 2), clics=I(g(r, 6))) for r in col(d, 1)],
               key=lambda x: x['f'])
gdn_res = dict(alcance=I(g(d[1], 11)), frec=N(g(d[1], 10)), cpm=N(g(d[1], 9)))
ct = collections.OrderedDict()
for r in col(d, 14):
    nm = g(r, 16) or 'Adaptables'
    k = nm.lower().replace('.jpg', '') if g(r, 16) else 'adaptables'
    x = ct.setdefault(k, dict(nombre=k if g(r, 16) else 'Anuncios adaptables', url='', imp=0, clics=0, dias=set()))
    x['imp'] += I(g(r, 17)); x['clics'] += I(g(r, 18)); x['dias'].add(g(r, 14))
    if g(r, 15): x['url'] = g(r, 15)
gdn_cre = []
for x in ct.values():
    dd = sorted(x.pop('dias')); x.update(desde=dd[0], hasta=dd[-1]); gdn_cre.append(x)
gdn_cre.sort(key=lambda x: -x['imp'])
gdn_dem = dem(d, 21, 25, 29, 2)

fechas = [r['f'] for r in meta_d + yt_d + gdn_d]
out = dict(actualizado=max(fechas), inicio=min(fechas),
           meta=dict(diario=meta_d, res=meta_res, cre=meta_cre, dem=meta_dem),
           yt=dict(diario=yt_d, res=yt_res, videos=yt_vid, vd=yt_vd, dem=yt_dem),
           gdn=dict(diario=gdn_d, res=gdn_res, cre=gdn_cre, dem=gdn_dem))
open(OUT, 'w', encoding='utf-8').write('window.TT_DATA = ' + json.dumps(out, ensure_ascii=False) + ';\n')

tot = lambda L_, k: sum(r[k] for r in L_)
print('rango', out['inicio'], out['actualizado'])
print('meta', len(meta_d), tot(meta_d, 'imp'), round(tot(meta_d, 'costo'), 2), meta_res)
print('yt', len(yt_d), tot(yt_d, 'imp'), round(tot(yt_d, 'costo'), 2), tot(yt_d, 'views'), yt_res, [(v['id'], v['views'], v['imp']) for v in yt_vid])
print('gdn', len(gdn_d), tot(gdn_d, 'imp'), round(tot(gdn_d, 'costo'), 2), tot(gdn_d, 'clics'), gdn_res, len(gdn_cre), 'cre imp', tot(gdn_cre, 'imp'))
print('meta cre', len(meta_cre), 'imp', tot(meta_cre, 'imp'))
print(json.dumps(meta_dem['total'], ensure_ascii=False)[:600])
print(json.dumps(yt_dem, ensure_ascii=False)[:400])
