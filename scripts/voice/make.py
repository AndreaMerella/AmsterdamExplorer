"""Record the missions as voice/<lang>/<id>.mp3: 38 is for ages 5-8, t38 for ages 9-14.

    pip install kokoro-onnx piper-tts soundfile numpy     (and ffmpeg, node, playwright)
    python scripts/voice/make.py <models dir> [en|nl] [id ...]

The models dir holds kokoro.onnx and voices.bin (github.com/thewh1teagle/kokoro-onnx,
release model-files-v1.0) and nl_NL-alex-medium.onnx with its .json (Piper).
English is Kokoro "af_heart" (Apache 2.0); Dutch is Piper "alex" (CC0 dataset).

Writes the start time of every line into VOICE in index.html, so the app can light up
the line being read. Rerun it for a mission whenever its text changes.
"""
import fcntl, glob, hashlib, json, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, 'index.html')
SR, GAP = 24000, 0.65
# How the English voice says Dutch words. None: let the Dutch rules decide
SOUNDS = {'hagelslag': 'hˈɑːxəlslˌɑx', 'Nijntje': 'nˈAntʃə', 'bakfiets': 'bˈɑkfˌits', 'stroopwafel': 'stɹˈOpwˌɑfəl',
          'Noord': 'nˈOɹt', 'Sarphati': 'sɑɹfˈɑti', 'De Pijp': 'də pˈAp', 'het IJ': 'hət ˈA', 'the IJ': 'ði ˈA', 'IJ': 'ˈA',
          'Begijnensloot': 'bəxˈAnənslˌOt', 'Begijnhof': 'bəxˈAnhˌɔf', 'Ruysdael': 'ɹˈWzdɑl', 'Uylenburgh': 'ˈWlənbˌɜɹx',
          'Houten Huys': 'hˈWtən hˈWs', 'ophaalbruggen': 'ˈɔphɑlbɹˌʌxən', 'ophaalbrug': 'ˈɔphɑlbɹˌʌx', 'op vlucht': 'ɔp vlˈɜht',
          'Jordaan': 'jɔɹdˈɑn', 'Gerard Dou': 'xˈAɹɑɹt dˈW', 'Museumkaart': 'myzˈAəmkˌɑɹt', 'koekje': 'kˈukjə',
          'Nachtwacht': 'nˈɑhtwˌɑht',
          **{a + 'gevel' + z: f'{b}hˌAvəl' + e for a, b in [('tuit', 'tˈWt'), ('lijst', 'lˈAst'), ('trap', 'tɹˈɑp'), ('klok', 'klˈɔk'),
             ('hals', 'hˈɑls'), ('punt', 'pˈʌnt')] for z, e in [('', ''), ('s', 's')]}, 'gevelstenen': 'hˈAvəlstˌAnən',
          'gracht': 'xɹˈɑxt', 'graag': 'xɹˈɑx',
          'Goedemorgen': 'xˌudəmˈɔɹxən', 'Goedemiddag': 'xˌudəmˈɪdɑx',
          **dict.fromkeys(['Dank je wel', 'Herengracht', 'Prinsengracht', 'Keizersgracht', 'Jan Steen', 'Frans Hals',
                           'Papegaai', 'Stationsplein', 'Waterlooplein', 'Westerkerk', 'Oude Kerk', 'Nieuwmarkt', 'Kalverstraat',
                           'Albert Cuyp', 'Ferdinand Bol', 'Govert Flinck', 'Hobbema', 'Het Houten', 'Vondelpark', 'Bosbaan',
                           'Gedempte', 'Stadspas', 'Centraal', 'Vogel', 'stiekem', 'jatten', 'gozer', 'mazzel',
                           'Mazzel', 'tof', 'sluis', 'Dick Bruna', 'Amsterdamse Bos', 'Alsjeblieft', 'alsjeblieft'])}
ACRONYMS = {'GVB', 'VOC', 'NDSM', 'XXX', 'IJ', 'UP'}
NUMBERS = {'en': ['one', 'two', 'three', 'four'], 'nl': ['één', 'twee', 'drie', 'vier']}

def spoken(text, lang):
    """What a person would say for the symbols on the page."""
    text = text.replace('\u00ad', '').replace('€1', 'one euro' if lang == 'en' else 'één euro').replace(' →', ',')
    text = re.sub(r'\((\d)\) ', lambda m: NUMBERS[lang][int(m[1]) - 1] + ', ', text)
    text = re.sub(r'\[(\w+)/(\w+)/(\w+)\]', r'\1, \2 of \3', text)
    text = re.sub(r'\b[A-ZÀ-Ý]{2,}\b', lambda m: m[0] if m[0] in ACRONYMS else m[0].lower(), text)
    return text[0].upper() + text[1:]

args = sys.argv[1:]
models = args.pop(0)
langs = [args.pop(0)] if args and args[0] in ('en', 'nl') else ['en', 'nl']
lines = json.loads(subprocess.check_output(['node', f'{ROOT}/scripts/voice/lines.js']))
ids = args or list(lines['en'])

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

def sound(word):
    if SOUNDS[word] is None:                 # Dutch sounds, in the nearest ones the American voice knows
        ph = _kokoro.tokenizer.phonemize(word, 'nl').strip()
        for a, b in [('ɛɪ', 'A'), ('ʌʊ', 'W'), ('œy', 'W'), ('yi', 'W'), ('eː', 'A'), ('oː', 'O'), ('aː', 'ɑ'), ('ɣ', 'x'),
                     ('ʋ', 'v'), ('r', 'ɹ'), ('ː', ''), ('ʲ', 'j')]:
            ph = ph.replace(a, b)
        return ph
    return SOUNDS[word]

def english(text):
    global _kokoro
    from kokoro_onnx import Kokoro
    _kokoro = _kokoro or Kokoro(f'{models}/kokoro.onnx', f'{models}/voices.bin')
    if text.startswith('Ik wil graag'):         # a whole Dutch sentence gets the Dutch voice
        return dutch(text.strip('"'))
    quote = re.search(r'"(Let op.+)"', text)
    if quote:
        return np.concatenate([english(text[:quote.start()].strip()), np.zeros(SR // 4), dutch(quote.group(1))])
    known = '|'.join(sorted(SOUNDS, key=len, reverse=True))
    ph = ''
    for p in re.split(rf'\b({known})\b', text):
        if not p: continue
        gap = ' ' if p[0].isspace() or p in SOUNDS and ph[-1:] not in ('"', '(', '-', '') and before.endswith(' ') else ''
        ph += gap + (sound(p) if p in SOUNDS else _kokoro.tokenizer.phonemize(p, 'en-us').strip() if re.search(r'\w', p) else p.strip())
        before = p
    a, sr = _kokoro.create(ph.strip(), voice='af_heart', speed=0.9, is_phonemes=True)
    return trim(resample(a, sr) if sr != SR else a)

def save(lang, i, cue):
    # Runs can go side by side: take turns, and only touch what this one recorded
    with open(__file__) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        page = open(PAGE, encoding='utf8').read()
        now = json.loads(re.search(r'const VOICE = (\{.*?\});', page).group(1))
        now[lang][i] = cue
        now[lang] = dict(sorted(now[lang].items(), key=lambda x: (x[0][0] == 't', int(x[0].lstrip('t')))))
        text = 'const VOICE = ' + json.dumps(now, separators=(',', ':')) + ';'
        open(PAGE, 'w', encoding='utf8').write(re.sub(r'const VOICE = \{.*?\};', lambda _: text, page))

for lang in langs:
    os.makedirs(f'{ROOT}/voice/{lang}', exist_ok=True)
    for i in ids:
        out, starts, at = [], [], 0.0
        for line in lines[lang][i]:
            a = (dutch if lang == 'nl' else english)(spoken(line, lang))
            starts.append(round(at, 2))
            out += [a, np.zeros(int(SR * GAP))]
            at += len(a) / SR + GAP
        mp3 = f'{ROOT}/voice/{lang}/{i}.mp3'
        with tempfile.NamedTemporaryFile(suffix='.wav') as w:
            sf.write(w.name, np.concatenate(out[:-1]).astype(np.float32), SR)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w.name, '-af', 'loudnorm=I=-17:TP=-1.5',
                            '-ar', str(SR), '-ac', '1', '-b:a', '32k' if i[0] == 't' else '40k', '-map_metadata', '-1', mp3], check=True)
        save(lang, i, [hashlib.sha1(open(mp3, 'rb').read()).hexdigest()[:6], *starts])
    print(lang, len(ids), 'recorded', flush=True)
