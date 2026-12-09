"""Run the four notebooks again, in order, with the Python that runs this script:
    Notebook_A -> Notebook_B -> Notebook_C -> Notebook_D

    python run_all.py           every notebook (about 10 minutes on a two-core laptop; Notebook_B takes most of it)
    python run_all.py B C       only the notebooks named (A, B, C, D)

Notebook_D runs its analysis only when out/G_protocol_confirmatory2.md is filled, frozen with SHA-256 and approved
(out/G_protocol2_approval.txt); otherwise it prints what is missing and skips the analysis without an error.
Each notebook is saved in place with its outputs and figures. Progress and any error are printed and written to
report/run_log.txt; if a notebook fails, the run stops there because the next one needs its output.
"""
import os, sys, json, time, tempfile, pathlib, subprocess, datetime

ROOT = pathlib.Path(__file__).resolve().parent
os.chdir(ROOT)
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOG = ROOT / 'report' / 'run_log.txt'; LOG.parent.mkdir(exist_ok=True)

def log(msg=''):
    print(msg, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f: f.write(msg + '\n')

NOTEBOOKS = {'A': 'Notebook_A_Japan_Data.ipynb', 'B': 'Notebook_B_Japan_Confirmatory.ipynb',
             'C': 'Notebook_C_Japan_Robustness_Figures.ipynb', 'D': 'Notebook_D_Japan_NewRound_H7_H9.ipynb'}
ORDER = ['A', 'B', 'C', 'D']
steps = [s for s in ORDER if s in [a.upper() for a in sys.argv[1:]]] or ORDER
log(f"\n===== run_all {datetime.datetime.now():%Y-%m-%d %H:%M} | Python {sys.version.split()[0]} | {sys.executable}")
log(f"notebooks: {' -> '.join(steps)}")

for mod, pkg in [('nbformat', 'nbformat'), ('nbclient', 'nbclient'), ('ipykernel', 'ipykernel')]:   # tools that execute notebooks
    try: __import__(mod)
    except ImportError:
        log(f'installing {pkg} ...'); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', pkg])
import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

# a kernel that is exactly this Python (a kernel called python3 registered by another Python would otherwise be used)
kroot = pathlib.Path(tempfile.mkdtemp(prefix='g_kernel_')); kdir = kroot / 'kernels' / 'g-run'; kdir.mkdir(parents=True)
json.dump({'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'], 'display_name': 'G run_all', 'language': 'python'},
          open(kdir / 'kernel.json', 'w', encoding='utf-8'))
os.environ['JUPYTER_PATH'] = str(kroot) + os.pathsep + os.environ.get('JUPYTER_PATH', '')

def run_notebook(tag):
    path = ROOT / NOTEBOOKS[tag]; nb = nbformat.read(path, as_version=4)
    code = [c for c in nb.cells if c.cell_type == 'code']; t0 = time.time()
    def on_start(cell, cell_index, **kw):
        if cell.cell_type != 'code': return
        k = next((i for i, c in enumerate(code, 1) if c is cell), 0)
        first = (cell.source.strip().splitlines() or [''])[0][:80]
        print(f'   {tag} cell {k}/{len(code)} ({time.time() - t0:5.0f} s) {first}', flush=True)
    client = NotebookClient(nb, timeout=None, kernel_name='g-run', resources={'metadata': {'path': str(ROOT)}}, on_cell_start=on_start)
    died = None
    try:
        client.execute(); ok = True
    except CellExecutionError:
        ok = False
    except Exception as e:
        ok = False; died = f'{type(e).__name__}: {e}'
    nbformat.write(nb, path)
    figs = sum(1 for c in code for o in c.get('outputs', []) if 'image/png' in o.get('data', {}))
    errs = [(i, c, o) for i, c in enumerate(code, 1) for o in c.get('outputs', []) if o.get('output_type') == 'error']
    if ok and not errs:
        log(f'OK  {NOTEBOOKS[tag]}: {len(code)} code cells, {figs} figures shown, {time.time() - t0:.0f} s'); return True
    if died:
        log(f'ERROR in {NOTEBOOKS[tag]}: the kernel stopped ({died}). Close other programs and run again: python run_all.py {tag}'); return False
    i, c, o = errs[0] if errs else (0, None, {'ename': 'error', 'evalue': 'see the notebook'})
    log(f"ERROR in {NOTEBOOKS[tag]}, code cell {i} of {len(code)}: {o.get('ename')}: {o.get('evalue')}")
    if c is not None: log('   cell starts with: ' + '\n   '.join(c.source.splitlines()[:3]))
    return False

t_all = time.time()
for s in steps:
    log(f'\n--- {s}: {NOTEBOOKS[s]}')
    if not run_notebook(s):
        log('Stopped. Open the notebook named above, read the red error under the cell, fix it, then run again from that notebook.'); sys.exit(1)
log(f'\nAll done in {time.time() - t_all:.0f} s. Results: out/ (same files as the scripts), figs/, report/.')
