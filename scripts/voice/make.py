"""Record the short missions (YOUNG in index.html) as voice/<lang>/<id>.mp3.

    pip install kokoro-onnx piper-tts soundfile numpy     (and ffmpeg, node)
    python scripts/voice/make.py <models dir> [en|nl] [id ...]

The models dir holds kokoro.onnx and voices.bin (github.com/thewh1teagle/kokoro-onnx,
release model-files-v1.0) and nl_NL-alex-medium.onnx with its .json (Piper).
English is Kokoro "af_heart" (Apache 2.0); Dutch is Piper "alex" (CC0 dataset).

Writes the start time of every line into VOICE in index.html, so the app can light up
the line being read. Rerun it for a mission whenever its short text changes.
"""
import fcntl, glob, hashlib, json, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, 'index.html')
SR, GAP = 24000, 0.65
# Dutch words the English voice would otherwise mangle
SOUNDS = {'hagelslag': 'hˈɑːxəlslˌɑx', 'Nijntje': 'nˈAntʃə', 'bakfiets': 'bˈɑkfˌits', 'stroopwafel': 'stɹˈOpwˌɑfəl',
          'Noord': 'nˈOɹt', 'Sarphati': 'sɑɹfˈɑti'}

args = sys.argv[1:]
models = args.pop(0)
langs = [args.pop(0)] if args and args[0] in ('en', 'nl') else ['en', 'nl']
page = open(PAGE, encoding='utf8').read()
block = re.search(r'const YOUNG = (\{.*?\n\});', page, re.S).group(1)
young = json.loads(subprocess.check_output(['node', '-e', f'console.log(JSON.stringify({block}))']))
ids = args or list(young)
cues = json.loads(re.search(r'const VOICE = (\{.*?\});', page).group(1))

def trim(a):
    loud = np.flatnonzero(np.abs(a) > 0.01)
    return a[max(0, loud[0] - 1200):loud[-1] + 2400]

def resample(a, sr):
    n = int(len(a) * SR / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)

_piper = _kokoro = None
def dutch(text):
    global _piper
    from piper import PiperVoice, SynthesisConfig
    _piper = _piper or PiperVoice.load(glob.glob(f'{models}/**/nl_NL-alex-medium.onnx', recursive=True)[0])
    a = np.concatenate([c.audio_float_array for c in _piper.synthesize(text, SynthesisConfig(length_scale=1.4, noise_scale=0.3, noise_w_scale=0.3))])
    return trim(resample(a, _piper.config.sample_rate))

def english(text):
    global _kokoro
    from kokoro_onnx import Kokoro
    _kokoro = _kokoro or Kokoro(f'{models}/kokoro.onnx', f'{models}/voices.bin')
    quote = re.search(r'"(.+)"', text)          # a Dutch sentence gets the Dutch voice
    if quote:
        return np.concatenate([english(text[:quote.start()].strip()), np.zeros(SR // 4), dutch(quote.group(1))])
    parts = re.split('(' + '|'.join(SOUNDS) + ')', text)
    ph = ''
    for p in parts:
        sound = SOUNDS.get(p) or (_kokoro.tokenizer.phonemize(p, 'en-us').strip() if re.search(r'\w', p) else p.strip())
        ph += sound if re.fullmatch(r'[^\w\s]*', p) or re.match(r'[.,!?]', p) else ' ' + sound
    a, sr = _kokoro.create(ph.strip(), voice='af_heart', speed=0.9, is_phonemes=True)
    return trim(resample(a, sr) if sr != SR else a)

for lang in langs:
    os.makedirs(f'{ROOT}/voice/{lang}', exist_ok=True)
    for i in ids:
        out, starts, at = [], [], 0.0
        for line in young[i][lang == 'nl']:
            a = (dutch if lang == 'nl' else english)(line)
            starts.append(round(at, 2))
            out += [a, np.zeros(int(SR * GAP))]
            at += len(a) / SR + GAP
        mp3 = f'{ROOT}/voice/{lang}/{i}.mp3'
        with tempfile.NamedTemporaryFile(suffix='.wav') as w:
            sf.write(w.name, np.concatenate(out[:-1]).astype(np.float32), SR)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w.name, '-af', 'loudnorm=I=-17:TP=-1.5',
                            '-ar', str(SR), '-ac', '1', '-b:a', '40k', '-map_metadata', '-1', mp3], check=True)
        cues[lang][i] = [hashlib.sha1(open(mp3, 'rb').read()).hexdigest()[:6], *starts]
    print(lang, len(ids), 'recorded', flush=True)

# Runs can go side by side: take turns, and only touch what this one recorded
lock = open(__file__)
fcntl.flock(lock, fcntl.LOCK_EX)
page = open(PAGE, encoding='utf8').read()
now = json.loads(re.search(r'const VOICE = (\{.*?\});', page).group(1))
for lang in langs:
    now[lang].update({i: cues[lang][i] for i in ids})
    now[lang] = dict(sorted(now[lang].items(), key=lambda x: int(x[0])))
page = re.sub(r'const VOICE = \{.*?\};', lambda _: 'const VOICE = ' + json.dumps(now, separators=(',', ':')) + ';', page)
open(PAGE, 'w', encoding='utf8').write(page)
