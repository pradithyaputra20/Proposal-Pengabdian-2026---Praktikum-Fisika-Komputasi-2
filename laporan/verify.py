import os
import re
import sys

def verify():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir)

    # 1. Check root directory contents
    root_files = sorted(f for f in os.listdir('.') if os.path.isfile(f))
    print('Laporan files:', root_files)

    # 2. Check Build directory contents
    if os.path.isdir('Build'):
        build_files = sorted(f for f in os.listdir('Build') if os.path.isfile(os.path.join('Build', f)))
        print('Build files count:', len(build_files), build_files)
    else:
        print('Build directory not present (run build.py first to check LaTeX log).')

    # 3. Check for em dashes or banned hype words in sections/ and appendices/
    banned = ['kritis', 'revolusioner', 'fundamental', 'ekstrim', 'mutakhir', 'terobosan', 'game-changer']
    tex_files = []
    for d in ['sections', 'appendices']:
        for f in sorted(os.listdir(d)):
            if f.endswith('.tex'):
                tex_files.append(os.path.join(d, f))

    violations = []
    for tf in tex_files:
        with open(tf, 'r', encoding='utf-8') as f:
            content = f.read()
        lines = content.split('\n')
        for i, l in enumerate(lines):
            l_clean = re.sub(r'%.*', '', l)
            if '—' in l_clean:
                violations.append(f'Em dash in {tf}:{i+1}: {l.strip()}')
            if '---' in l_clean:
                violations.append(f'Triple dash in {tf}:{i+1}: {l.strip()}')
        for b in banned:
            matches = re.findall(rf'\b{b}\b', content, re.IGNORECASE)
            if matches:
                violations.append(f'Banned word "{b}" found in {tf}')

    print('Style violations count:', len(violations))
    for v in violations:
        print('  -', v)

    # 4. Check log for overfull / warnings
    log_path = os.path.join('Build', 'Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.log')
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            log_text = f.read()

        overfulls = [l for l in log_text.split('\n') if 'Overfull \\hbox' in l]
        print('Overfull \\hbox count:', len(overfulls))
        for o in overfulls[:10]:
            print('  -', o)

        pages_match = re.search(r'Output written on [^(]+\((\d+)\s+pages', log_text)
        if pages_match:
            print('Total PDF pages:', pages_match.group(1))

    if violations:
        sys.exit(1)

if __name__ == '__main__':
    verify()
