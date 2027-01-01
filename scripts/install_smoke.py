"""Offline smoke test of an explicitly reviewed local Attendance Planner development wheel."""
import argparse
import base64
import configparser
import csv
from email.parser import BytesParser
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

NAME = 'attendance-convergence-planner'
VERSION = '0.1.0.dev0'
DIST = 'attendance_convergence_planner-' + VERSION + '.dist-info/'
WHEEL_NAME = 'attendance_convergence_planner-' + VERSION + '-py3-none-any.whl'
# Exact current reviewed arithmetic entrypoints and original license.
CONTENT = {'attendance.py':'0b1536abf2b1552c621bf3058917a07ae35d7d40ef0eb9f7a4208dc0dc15bee2',
           'event_plan.py':'d58ff9a09e25ef7ab5363bafad1ae6d16efab315b8fedffa4ef2cc05364ff10c',
           DIST+'licenses/LICENSE':'b761ab551d2824e6b5b3a59d194f92d03fe9938a1e5e6175a7097497a02df0ed'}
ENTRYPOINTS = {'attendance-planner':'attendance:main', 'attendance-event-plan':'event_plan:main'}
ALLOWED = set(CONTENT) | {DIST+x for x in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD')}
MAX_WHEEL = 1024 * 1024


def sha(data): return hashlib.sha256(data).hexdigest()


def fail(message): raise ValueError(message)


def verify_wheel(path, checksum):
    checksum = checksum.lower()
    if not re.fullmatch(r'[0-9a-f]{64}', checksum): fail('Supply an independently reviewed SHA-256 checksum')
    if path.name != WHEEL_NAME or path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_WHEEL:
        fail('Supply the explicit regular reviewed local development wheel, not a registry package name')
    data = path.read_bytes()
    if len(data) > MAX_WHEEL or sha(data) != checksum: fail('Local wheel SHA-256 mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        members = wheel.infolist()
        if (len(members)!=len(ALLOWED) or {x.filename for x in members}!=ALLOWED or
            any(x.is_dir() or stat.S_IFMT(x.external_attr >> 16) not in (0,stat.S_IFREG) or x.file_size > MAX_WHEEL for x in members) or
            sum(x.file_size for x in members)>MAX_WHEEL):
            fail('Wheel members do not match the reviewed package allowlist')
        files={name:wheel.read(name) for name in ALLOWED}
    for name,expected in CONTENT.items():
        if sha(files[name])!=expected:fail(f'Reviewed package source/license differs: {name}')
    metadata=BytesParser().parsebytes(files[DIST+'METADATA'])
    if metadata.get('Name')!=NAME or metadata.get('Version')!=VERSION or metadata.get_all('Requires-Dist'):
        fail('Unexpected distribution identity or runtime dependency')
    wheel_metadata=BytesParser().parsebytes(files[DIST+'WHEEL'])
    if wheel_metadata.get('Root-Is-Purelib')!='true' or wheel_metadata.get_all('Tag')!=['py3-none-any']:
        fail('Unexpected development wheel platform or binary metadata')
    entry=configparser.ConfigParser(interpolation=None);entry.read_string(files[DIST+'entry_points.txt'].decode('utf-8'))
    if entry.sections()!=['console_scripts'] or dict(entry['console_scripts'])!=ENTRYPOINTS:
        fail('Unexpected installed command entrypoints')
    rows=list(csv.reader(io.StringIO(files[DIST+'RECORD'].decode('utf-8'))))
    if len(rows)!=len(ALLOWED) or any(len(row)!=3 for row in rows) or {row[0] for row in rows}!=ALLOWED:
        fail('Invalid wheel RECORD member list')
    for name,digest,length in rows:
        if name==DIST+'RECORD':
            if digest or length:fail('Unexpected RECORD self-entry')
        else:
            calculated='sha256='+base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).decode().rstrip('=')
            if digest!=calculated or length!=str(len(files[name])):fail('Wheel RECORD integrity check failed')
    return data


def child_environment(root):
    # Do not inherit pip config, proxies, PYTHONPATH, user package settings or credentials.
    env={k:os.environ[k] for k in ('PATH','SystemRoot','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','SystemDrive') if k in os.environ}
    home=root/'home';home.mkdir();tmp=root/'tmp';tmp.mkdir()
    env.update(HOME=str(home),USERPROFILE=str(home),APPDATA=str(home/'appdata'),LOCALAPPDATA=str(home/'localappdata'),
               TMPDIR=str(tmp),TEMP=str(tmp),TMP=str(tmp),PYTHONNOUSERSITE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8',
               PIP_CONFIG_FILE=os.devnull,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
    return env


def run(argv, cwd, env, success=True):
    completed=subprocess.run([str(x) for x in argv],cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                             capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    if success and completed.returncode!=0:fail('Local child failed: '+completed.stderr[-1000:])
    if not success and completed.returncode==0:fail('Invalid fictional input unexpectedly succeeded')
    return completed


def require(predicate, detail):
    if not predicate:fail('Installed command smoke failed: '+detail)


def smoke(data, checksum, scratch=None):
    with tempfile.TemporaryDirectory(prefix='attendance-install-smoke-',dir=scratch) as temporary:
        root=Path(temporary);env=child_environment(root);work=root/'unrelated-cwd';work.mkdir()
        wheel=root/WHEEL_NAME;wheel.write_bytes(data)
        venv=root/'venv';run([sys.executable,'-I','-m','venv',venv],work,env)
        bindir=venv/('Scripts' if os.name=='nt' else 'bin')
        python=bindir/('python.exe' if os.name=='nt' else 'python')
        suffix='.exe' if os.name=='nt' else ''
        planner=bindir/('attendance-planner'+suffix);events=bindir/('attendance-event-plan'+suffix)
        run([python,'-I','-m','pip','--isolated','install','--no-index','--no-deps','--no-input','--disable-pip-version-check','--no-cache-dir',wheel],work,env)
        location=json.loads(run([python,'-I','-c',
            'import importlib.metadata as m,json,sys; d=m.distribution("attendance-convergence-planner"); print(json.dumps({"prefix":sys.prefix,"version":d.version,"requires":d.requires or [],"modules":[str(d.locate_file(x)) for x in ("attendance.py","event_plan.py")]}))'],work,env).stdout)
        require(Path(location['prefix']).resolve()==venv.resolve() and location['version']==VERSION and not location['requires'],'isolated install location/version/dependencies')
        for name,module in zip(('attendance.py','event_plan.py'),location['modules']):
            require(Path(module).resolve().is_relative_to(venv.resolve()) and sha(Path(module).read_bytes())==CONTENT[name], 'installed module bytes '+name)
        for command in (planner,events):
            require(command.is_file(),'generated console entrypoint '+command.name)
            require('usage:' in run([command,'--help'],work,env).stdout.lower(),'help '+command.name)
        projected=json.loads(run([planner,'project','--attended','61','--total','90','--pattern','AAMAA','--cycles','1','--json'],work,env).stdout)
        require(projected['final']['attended']==65 and projected['final']['total']==95 and projected['final']['fraction']=='13/19','fictional projection')
        target=json.loads(run([planner,'target','--attended','65','--total','95','--percent','75','--json'],work,env).stdout)
        require(target['minimum_consecutive_attends']==25 and target['final']['fraction']=='3/4','exact target')
        invalid=run([planner,'project','--attended','2','--total','1','--pattern','A','--cycles','1'],work,env,False)
        require('attended cannot exceed total classes' in invalid.stderr,'invalid count rejected')
        fixture=work/'fictional-plan.json'
        fixture.write_text(json.dumps({'target_percent':'75','courses':[
            {'name':'Fictional Course A','attended':30,'held':39,'events':['missed','missed'],'remaining_after_events':3},
            {'name':'Fictional Course B','attended':5,'held':7,'events':['cancelled','pending_leave'],'remaining_after_events':2}]}),encoding='utf-8')
        before=fixture.read_bytes();event=json.loads(run([events,fixture,'--json'],work,env).stdout)
        a,b=event['courses'];require(event['target_fraction']=='3/4' and a['after_events']['fraction']=='30/41' and a['best_case_end']['fraction']=='3/4' and a['end_target_status']=='reachable' and a['required_attends_to_finish_at_target']==3,'fictional event course A')
        require(b['after_events']['fraction']=='5/8' and b['best_case_end']['fraction']=='7/10' and b['pending_leave_periods_assumed_missed']==1 and b['end_target_status']=='unreachable','fictional cancelled/pending events')
        require(fixture.read_bytes()==before,'event fixture unchanged')
        bad=work/'invalid-fictional.json';bad.write_text('{"target_percent":"75","courses":[]}',encoding='utf-8')
        require('courses must be a nonempty list' in run([events,bad,'--json'],work,env,False).stderr,'invalid event plan rejected')
        require(sha(wheel.read_bytes())==checksum.lower(),'staged wheel unchanged')
    return {'status':'offline_install_smoke_passed','package':NAME,'version':VERSION,'wheel_sha256':checksum.lower(),
            'platform':platform.platform(),'python':sys.version.split()[0],'commands':list(ENTRYPOINTS),
            'checks':['reviewed wheel checksum and exact module/license/RECORD/entrypoints','isolated wheel install and code hashes','both console help commands','fictional projection and target','invalid count rejected','fictional event plan and invalid plan','fixture wheel/input unchanged'],'runtime_dependencies':0,'temporary_environment_removed':True,'official_policy_or_real_records':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wheel',required=True,type=Path,help='explicit reviewed local development wheel')
    parser.add_argument('--sha256',required=True,help='expected SHA-256 from the reviewed wheel source')
    parser.add_argument('--scratch',type=Path,help='optional existing writable scratch directory; temporary venv cleaned up')
    args=parser.parse_args()
    try:
        data=verify_wheel(args.wheel,args.sha256)
        print(json.dumps(smoke(data,args.sha256,args.scratch),indent=2))
        return 0
    except (OSError,ValueError,zipfile.BadZipFile,configparser.Error,subprocess.TimeoutExpired) as exc:
        parser.exit(1,f'Attendance smoke held: {exc}\n')


if __name__=='__main__':raise SystemExit(main())
