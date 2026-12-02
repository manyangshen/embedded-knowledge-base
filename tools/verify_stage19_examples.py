#!/usr/bin/env python3
"""Run selected self-contained C examples from registered documents on the host."""
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
# One example per document; keys are registry IDs, values are literal expected stdout.
EXPECTED = {
  1:'Hello 0\nHello 1\nHello 2\n',
  8:'4660\n', 10:'counter=20000\n',
  11:'0 0 AND=0 XOR=0\n0 1 AND=0 XOR=1\n1 0 AND=0 XOR=1\n1 1 AND=1 XOR=0\nedge 0: state=1\nedge 1: state=1\nedge 2: state=2\nedge 3: state=3\n',
  12:'full rejects: 1\n0 1 2 3 \n', 13:'unloaded=1.500 V, tau=0.001000 s, fc=159.15 Hz\n',
  14:'5\n', 15:'big=4660 little=13330 acc=5\n', 16:'trial rollback and confirmation: ok\n',
  17:'higher priority standard ID: 0x120\n', 18:'d=1.000 q=0.000\n', 20:'0 1 9 8\n',
  21:'42\n', 24:'1000.00\n', 26:'hello\n', 27:'device descriptor header: length=18 type=1\n',
  28:'produced=5 consumed=4 overrun=3\n', 29:'0.0098\n0.0194\n0.0288\n0.0380\n0.0471\n',
  30:'0.2000\n0.3600\n0.4880\n0.5904\n0.6723\n', 31:'wait\n',
  32:'0.600\n0.700\n0.800\n0.900\n1.000\n', 33:'1\n', 34:'average = 0.1398 mA\n',
  35:'0.2\n0.4\n0.6\n0.8\n1.0\n', 36:'0.110 mA\n', 37:'valid=1\n',
  38:'initialized=42 zeroed=0\n', 40:'review required: board outline\nreview required: DRC\nreview required: BOM\nreview required: fabrication files\n',
  44:'firmware version: 0.1.0-demo\n', 54:'serial=DEMO-001 result=PASS\n',
  107:'simulated PC: 0x1234\n', 115:'period=0.002000 s frequency=500.0 Hz\n',
  120:'basics\nperipherals\nproject\nreview\n', 121:'GPIO: general-purpose input/output\n',
}

def run(args, cwd):
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=10)
    if result.returncode:
        raise RuntimeError(f'{args}: exit {result.returncode}\n{result.stderr}')
    return result.stdout


def main():
    registry = (ROOT / 'docs/id-registry.md').read_text(encoding='utf-8')
    entries = dict(re.findall(r'^\| (ekb-doc-\d+) \| ([^|]+?) \|', registry, re.M))
    print(run(['gcc', '--version'], ROOT).splitlines()[0])
    print('Flags: gcc -std=c11 -Wall -Wextra -Werror [-pthread] example.c -o example -lm')
    count = 0
    for number, expected in EXPECTED.items():
        ident = f'ekb-doc-{number:06d}'
        path = (ROOT / entries[ident]).resolve()
        path.relative_to(ROOT)
        if path.relative_to(ROOT).parts[:2] == ('eval', 'holdout'):
            raise ValueError('holdout forbidden')
        body = path.read_text(encoding='utf-8').split('\n---\n', 1)[1]
        blocks = re.findall(r'^```c\s*\n(.*?)^```', body, re.M | re.S)
        with tempfile.TemporaryDirectory(prefix='ekb-stage19-') as tmp:
            work = pathlib.Path(tmp)
            if number == 14:
                for name, code in zip(('add.h', 'add.c', 'main.c'), blocks[:3], strict=True):
                    (work / name).write_text(code, encoding='utf-8')
                run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-c','add.c','-o','add.o'], work)
                run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-c','main.c','-o','main.o'], work)
                run(['gcc','main.o','add.o','-o','example'], work)
            else:
                code = next(block for block in blocks if 'main(' in block)
                (work / 'example.c').write_text(code, encoding='utf-8')
                run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-pthread','example.c','-o','example','-lm'], work)
            output = run(['./example'], work)
        if output != expected:
            raise AssertionError(f'{ident}: expected {expected!r}, got {output!r}')
        print(f'{ident} | {entries[ident]} | gcc=0 run=0 | stdout={output!r}')
        count += 1
    print(f'PASS: {count}/{len(EXPECTED)}')

if __name__ == '__main__':
    main()
