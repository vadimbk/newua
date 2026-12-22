"""flux_fill.py <out dir> <tcom-group id>...: the centre TCOM logo of a tcom-group photo repainted by FLUX.2 klein 9B (ComfyUI on the
Spark, port 18188), only inside the logo box; everything outside the box stays the source pixels.
The 500x500 photo goes up as 1024x1024; the box (rows 206-294, cols 142-358 of the 500 frame) is the noise mask; the whole photo is
also the reference latent, so the model sees the goods around the logo. The repainted box is pasted back with a soft 6 px edge.
Output <out dir>/<id>.png and <id>_cmp.jpg (source | result, logo zone enlarged). Options: --denoise=<0..1> (default 1.0), --seed=, --ids=<file of ids>; --boxes=<json id -> [y0, y1, x0, x1, source path below the site root]> (corner Tcom logo of a cleaned picture; a 6th field 'c' = the centre TCOM prompt); an id with an output already is skipped."""
import json, os, sys, time, urllib.request, uuid
import cv2, numpy as np
ROOT = '/var/www/ls.radio-shop.com.ua'
ENV = dict(l.strip().split('=', 1) for l in open(os.path.join(ROOT, '.env')) if '=' in l and not l.startswith('#'))
HOST = ENV['SPARK_BASE_URL'].strip('"\'').split('://')[1].split(':')[0].split('/')[0]; API = 'http://%s:18188' % HOST
OUT = sys.argv[1]; IDS = [a for a in sys.argv[2:] if not a.startswith('--')]; OPT = dict(a[2:].split('=', 1) for a in sys.argv[2:] if a.startswith('--'))
DEN = float(OPT.get('denoise', 1.0)); BOXES = json.load(open(OPT['boxes'])) if OPT.get('boxes') else {}; SEED = int(OPT.get('seed', 7)); os.makedirs(OUT, exist_ok=True)
BOX = (206, 294, 142, 358); S = 1024
PROMPT_LOGO = ('Remove the grey "Tcom" logo with a small orange triangle (a watermark) from the product photo. Restore the product '
               'and the background behind it exactly as they continue around it. Keep everything else unchanged. No text, no logo.')
PROMPT = ('Remove the semi-transparent "TCOM" watermark logo (red square with a white letter T and grey letters COM in a thin frame) '
          'from the centre of the product photo. Restore the product surface, labels and background behind it exactly as they continue '
          'around it. Keep everything else unchanged. Clean product photo, no text overlay, no watermark.')

def post(path, data, ctype):
    r = urllib.request.Request(API + path, data=data, headers={'Content-Type': ctype}); return json.loads(urllib.request.urlopen(r, timeout=120).read())

def upload(name, png):
    b = uuid.uuid4().hex; body = (('--%s\r\nContent-Disposition: form-data; name="image"; filename="%s"\r\nContent-Type: image/png\r\n\r\n' % (b, name)).encode()
                                 + png + ('\r\n--%s\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--%s--\r\n' % (b, b)).encode())
    return post('/upload/image', body, 'multipart/form-data; boundary=' + b)['name']

def run(i):
    box = BOXES.get(i); y = cv2.imread(os.path.join(ROOT, box[4]) if box else os.path.join(ROOT, 'save/tcom/img', i + '.jpg')); B = box[:4] if box else BOX; big = cv2.resize(y, (S, S), interpolation=cv2.INTER_LANCZOS4)
    m = np.zeros((500, 500), np.uint8); m[B[0]:B[1], B[2]:B[3]] = 255; mb = cv2.resize(m, (S, S), interpolation=cv2.INTER_NEAREST)
    rgba = cv2.cvtColor(big, cv2.COLOR_BGR2BGRA); rgba[..., 3] = 255
    im = upload('tg_%s.png' % i, cv2.imencode('.png', big)[1].tobytes()); mk = upload('tgm_%s.png' % i, cv2.imencode('.png', cv2.cvtColor(mb, cv2.COLOR_GRAY2BGR))[1].tobytes())
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'flux-2-klein-9b-fp8.safetensors', 'weight_dtype': 'default'}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_8b_fp8mixed.safetensors', 'type': 'flux2'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'flux2-vae.safetensors'}},
         '4': {'class_type': 'LoadImage', 'inputs': {'image': im}},
         '5': {'class_type': 'LoadImageMask', 'inputs': {'image': mk, 'channel': 'red'}},
         '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': PROMPT_LOGO if box and box[5:] != ['c'] else PROMPT, 'clip': ['2', 0]}},
         '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': '', 'clip': ['2', 0]}},
         '8': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['4', 0], 'vae': ['3', 0]}},
         '9': {'class_type': 'ReferenceLatent', 'inputs': {'conditioning': ['6', 0], 'latent': ['8', 0]}},
         '10': {'class_type': 'SetLatentNoiseMask', 'inputs': {'samples': ['8', 0], 'mask': ['5', 0]}},
         '11': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'seed': SEED, 'steps': 8, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'simple',
                                                    'positive': ['9', 0], 'negative': ['7', 0], 'latent_image': ['10', 0], 'denoise': DEN}},
         '12': {'class_type': 'VAEDecode', 'inputs': {'samples': ['11', 0], 'vae': ['3', 0]}},
         '13': {'class_type': 'SaveImage', 'inputs': {'images': ['12', 0], 'filename_prefix': 'tcomfill'}}}
    pid = post('/prompt', json.dumps({'prompt': g}).encode(), 'application/json')['prompt_id']
    for _ in range(300):
        time.sleep(1); h = json.loads(urllib.request.urlopen(API + '/history/' + pid, timeout=60).read())
        if pid in h and h[pid].get('outputs'): break
    else: raise SystemExit('timeout ' + i)
    o = h[pid]['outputs']['13']['images'][0]
    png = urllib.request.urlopen(API + '/view?filename=%s&subfolder=%s&type=%s' % (o['filename'], o['subfolder'], o['type']), timeout=60).read()
    r = cv2.resize(cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR), (500, 500), interpolation=cv2.INTER_AREA)
    w = cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7), np.uint8)).astype(np.float32) / 255, (0, 0), 3)[..., None]
    F = (w * r + (1 - w) * y).round().clip(0, 255).astype(np.uint8); cv2.imwrite(os.path.join(OUT, i + '.png'), F)
    c = lambda q: cv2.resize(q[max(B[0] - 36, 0):B[0] + 124, max(B[2] - 30, 0):max(B[2] - 30, 0) + 280], (560, 320), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(OUT, i + '_cmp.jpg'), np.hstack([c(y), c(F)]), [cv2.IMWRITE_JPEG_QUALITY, 90])

if OPT.get('ids'): IDS = open(OPT['ids']).read().split()
for i in IDS:
    if os.path.exists(os.path.join(OUT, i + '.png')): continue
    t = time.time()
    try: run(i)
    except Exception as e: print(i, 'error', e, flush=True); continue; print(i, round(time.time() - t, 1), 's', flush=True)
