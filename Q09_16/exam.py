"""6조 2단계. python3 exam.py plan | run 9 | run all | report
Only 'run' uses GPIO. Each session has its own PID, settings, and measured runs.
"""
import argparse
import csv
import datetime
import glob
import json
import math
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np
import PATH_PLAN as pp

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
ACTIVE = OUT / 'active.txt'
V = 5.0
DT = pp.DT
POINTS = {
    'line': [(0, 0), (50, 50)],
    'diamond': [(0, 0), (25, 25), (50, 0), (25, -25), (0, 0)],
    'square': [(0, 0), (50, 0), (50, 50), (0, 50), (0, 0)],
}
FILES = ['exam.py', 'PATH_PLAN.py', 'XY_TRACK.c', 'README.md']
QUESTIONS = list(range(9, 17))


def cases(cfg):
    lo, base, hi = cfg['accels']
    mid, full = cfg['overlaps']
    line = [('line', a, 0) for a in (base, lo, hi)]
    diamond = [('diamond', a, 0) for a in (lo, hi)]
    circle = [('circle', a, 0) for a in (lo, hi)]
    square = [('square', base, r) for r in (0, mid, full)]
    return {9: line[:1], 10: line, 11: diamond[:1], 12: diamond,
            13: circle[:1], 14: circle, 15: square,
            16: [('square', a, full) for a in (base, lo, hi)]}


def key(case):
    shape, a, ratio = case
    return '{}_a{}_o{}'.format(shape, str(float(a)), str(float(ratio)))


def plan(case):
    shape, a, ratio = case
    # Distance along the ideal square is evaluated against its four straight sides,
    # even when the simultaneous commands round off the corner.
    path = (pp.Circle((25, 0), V, a) if shape == 'circle'
            else pp.Waypoints(POINTS[shape], V, a))
    if shape != 'square':
        return path, np.column_stack(path.targets()), 0.
    # Shift each next start into the preceding deceleration by rho * (V/a).
    # Add displacements, not absolute positions. All turns are orthogonal.
    s = pp.trapezoid(50., V, a)
    steps = len(s) - 1
    overlap = int(round(ratio * V / a / DT))
    gap = steps - overlap
    last = 3 * gap + steps
    k = np.arange(last + 1 + int(round(pp.HOLD_S / DT)))
    pos = np.zeros((len(k), 2))
    for i, direction in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        pos += s[np.clip(k - i * gap, 0, steps), None] * np.array(direction)
    return path, np.column_stack((k * DT, pos)), overlap * DT


def new_config(args, gains):
    cfg = dict(gains=gains, accels=args.accels or [2., 5., 20.],
               overlaps=args.overlaps or [.5, 1.])
    a, b, c = cfg['accels']
    m, r = cfg['overlaps']
    if not (V*V/math.sqrt(1250) < a < b < c and math.isfinite(c)):
        sys.exit('Need 3 increasing finite accelerations above 0.708 mm/s^2 for a cruise interval.')
    if not 0 < m < r <= 1:
        sys.exit('Need 0 < middle overlap < high overlap <= 1')
    if len({round(x*V/b/DT) for x in (0,m,r)}) != 3 or round(r*V/c/DT) < 1:
        sys.exit('Overlaps cannot be distinguished at 10 ms. Change accelerations or ratios.')
    if gains is not None and (len(gains)!=6 or not all(math.isfinite(v) and v>=0 for v in gains)
                              or gains[0]<=0 or gains[3]<=0):
        sys.exit('Check six gains: XP XI XD YP YI YD, both P > 0.')
    return cfg


def save_one(case, folder):
    path, ref, overlap = plan(case)
    folder.mkdir(parents=True, exist_ok=True)
    pp.save_targets(folder/'reference.csv', *ref.T)
    return path, ref, overlap


def measure(case, folder, gains, tracker):
    _, ref, _ = save_one(case, folder)
    print('RUN', key(case), '%.2f s including hold' % ref[-1,0], flush=True)
    subprocess.run(['sudo', str(tracker), str(folder/'reference.csv'),
                    str(folder/'result.csv')] + list(map(str, gains)) + ['216'], check=True)


def read_run(case, folder):
    path, ref, overlap = plan(case)
    z = np.loadtxt(folder/'result.csv', delimiter=',', skiprows=1, ndmin=2)
    if (z.shape != (len(ref), 5) or not np.isfinite(z).all()
            or not np.allclose(z[:,3:], ref[:,1:], atol=0.00006, rtol=0)
            or np.any(np.diff(z[:,0]) < 0) or np.any(np.linalg.norm(z[:,1:3]-z[:,3:], axis=1)>20)):
        raise ValueError('Incomplete or mismatched result: ' + str(folder))
    t,x,y,_,_ = z.T
    err = path.contour_error(x,y)
    i = int(err.argmax())
    end = np.linalg.norm(z[-1,1:3] - ref[-1,1:])
    warning = end > .5 or np.min(np.ptp(z[:,1:3], axis=0)) < 1
    stats = [case[0], case[1], case[2], overlap, round(ref[-1,0]-pp.HOLD_S,3),
             t[-1], round(float(err[i]),6), round(float(np.sqrt(np.mean(err**2))),6),
             t[i], round(float(end),5), 'CHECK' if warning else '']
    np.savetxt(folder/'contour.csv', np.column_stack((t,err)), delimiter=',',
               header='time_s,contour_mm', comments='', fmt='%.7f')
    if warning:
        print('CHECK measured travel / end position:', folder)
    return path,z,err,stats


def draw(q, rows, dest, cfg):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    colors = ['#12639b','#d35514','#00796b']
    fig, (xy, et) = plt.subplots(1,2,figsize=(12.5,5.3),gridspec_kw={'width_ratios':[1,1.5]})
    xy.plot(*rows[0][0].outline(), '--', color='#30353e', lw=2.3, label='Ideal geometry')
    notes = []
    for (path,z,err,st), color in zip(rows,colors):
        t,x,y,tx,ty = z.T
        label = 'a={:g}'.format(st[1])
        if st[0]=='square':
            label += '  overlap={:.0%} ({:.2f}s)'.format(st[2],st[3])
        xy.plot(x,y,color=color,lw=1.35,label=label)
        i = int(err.argmax())
        xy.plot(x[i],y[i],marker='x',color=color,ms=7)
        et.plot(t,err,color=color,lw=1.1,label=label)
        et.plot(t[i],err[i],marker='o',color=color,ms=4)
        notes.append('{}   peak {:.4f} mm   RMS {:.4f} mm   move {:.2f} s  {}'.format(
            label,st[6],st[7],st[4],st[-1]))
    xy.set(xlabel='X (mm)',ylabel='Y (mm)',title='Measured path   /   x = peak error')
    xy.set_aspect('equal',adjustable='box')
    et.set(xlabel='Elapsed time (s)',ylabel='Shortest distance (mm)',title='Contour error vs. time')
    et.set_ylim(bottom=0)
    for ax in (xy,et):
        ax.grid(alpha=.22)
        ax.legend(fontsize=8,loc='best')
    fig.suptitle('Q{}    {}    /    5 mm/s    /    a in mm/s²    /    X PID {}    Y PID {}'.format(
        q,rows[0][3][0].upper(),' '.join('%g'%x for x in cfg['gains'][:3]),
        ' '.join('%g'%x for x in cfg['gains'][3:])),fontsize=12)
    fig.subplots_adjust(left=.065,right=.98,bottom=.28,top=.84,wspace=.26)
    fig.text(.5,.028,'\n'.join(notes),ha='center',va='bottom',fontsize=10,linespacing=1.45)
    fig.savefig(dest,dpi=150)
    plt.close(fig)


def package(q, cfg, session):
    command = ('python3 exam.py run {} --new --gains {} --accels {} --overlaps {}'.format(
        q, *[' '.join(map(str,cfg[k])) for k in ('gains','accels','overlaps')]))
    with zipfile.ZipFile(session/('Q%d_source.zip'%q),'w',zipfile.ZIP_DEFLATED) as f:
        for name in FILES:
            f.write(HERE/name, 'Q%d/%s'%(q,name))
        f.writestr('Q%d/REPRODUCE.txt'%q,
                   'Q%d on Raspberry Pi, inside this folder.\nsudo encoder_fix c\n%s\n'%(q,command))


def report(session, cfg, changed=None):
    plans = cases(cfg)
    results = {}
    for q, group in plans.items():
        for case in group:
            folder = session/key(case)
            if case not in results and (folder/'complete').exists():
                results[case] = read_run(case, folder)
        if not all(k in results for k in group) or (changed and changed not in group):
            continue
        dest = session/('Q%02d.png'%q)
        draw(q, [results[k] for k in group], dest, cfg)
        if q in (11,13,15):
            package(q,cfg,session)
        print('READY',dest,flush=True)
    with (session/'summary.csv').open('w',newline='',encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow('shape,a_mm_s2,overlap_ratio,overlap_s,planned_move_s,logged_s_incl_hold,peak_mm,rms_mm,peak_at_s,end_error_mm,review'.split(','))
        writer.writerows(row[3] for row in results.values())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['plan','run','report'])
    p.add_argument('questions',nargs='*',help='9 to 16 or all')
    p.add_argument('--gains',type=float,nargs=6,metavar='PID')
    p.add_argument('--accels',type=float,nargs=3,metavar='A')
    p.add_argument('--overlaps',type=float,nargs=2,metavar='R')
    p.add_argument('--new',action='store_true',help='start a fresh session; keep earlier results')
    args=p.parse_args()
    if args.questions and args.questions!=['all'] and any(q not in list(map(str,QUESTIONS)) for q in args.questions):
        p.error('Specify 9 through 16 or all')
    if args.mode=='run' and (not sys.platform.startswith('linux') or not Path('/proc/device-tree/model').exists()):
        sys.exit('Use run on the Raspberry Pi. For offline work use plan.')
    if args.mode=='run' and not args.questions:
        p.error('Choose questions, e.g. run 9 or run all')
    selected = list(map(int,args.questions)) if args.questions and args.questions!=['all'] else QUESTIONS
    if args.mode=='plan':
        cfg = new_config(args, args.gains)
        session = OUT/'plan_only'
    else:
        if args.mode=='report' and (args.new or args.gains or args.accels or args.overlaps):
            p.error('report uses the saved configuration')
        if ACTIVE.is_file() and not args.new:
            session = OUT/ACTIVE.read_text().strip()
            cfg = json.loads((session/'config.json').read_text())
            for name in ('gains','accels','overlaps'):
                if getattr(args,name) and getattr(args,name)!=cfg[name]:
                    p.error('Different settings. Use --new with all six gains.')
        elif args.mode=='report':
            p.error('No measured session yet')
        else:
            gains = args.gains
            if not gains:
                gains = list(map(float,input('Enter XP XI XD YP YI YD (space-separated): ').split()))
            cfg = new_config(args,gains)
            session = OUT/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            session.mkdir(parents=True)
            (session/'config.json').write_text(json.dumps(cfg,indent=2))
            ACTIVE.write_text(session.name)
    print('FOLDER',session,'\nSETTINGS',cfg,flush=True)
    if args.mode=='report':
        report(session,cfg)
        return
    jobs = list(dict.fromkeys(c for q in selected for c in cases(cfg)[q]))
    if args.mode=='plan':
        for case in jobs:
            _,ref,overlap=save_one(case,session/key(case))
            print(key(case),'%.2f s; overlap %.2f s'%(ref[-1,0],overlap))
        print('PLANNED ONLY. No GPIO, no measured data.')
        return
    if glob.glob('/sys/bus/platform/drivers/rotary-encoder/rotary@*'):
        sys.exit('Run sudo encoder_fix c on the Pi first.')
    import fcntl
    with (OUT/'run.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        tracker = session/'XY_TRACK'
        subprocess.run(['gcc','-Wall','-O2','-o',str(tracker),str(HERE/'XY_TRACK.c'),'-lwiringPi','-lm'],check=True)
        for case in jobs:
            folder=session/key(case)
            if (folder/'complete').exists():
                print('REUSE',key(case))
                continue
            measure(case,folder,cfg['gains'],tracker)
            row=read_run(case,folder)
            print('peak %.5f mm, RMS %.5f mm'%(row[3][6],row[3][7]))
            (folder/'complete').touch()
            report(session,cfg,changed=case)
            if row[3][-1]:
                sys.exit('Inspect measured path before continuing. Use --new to repeat with new settings.')
        print('Done. Use python3 exam.py report to rebuild outputs.')

if __name__=='__main__':
    main()
