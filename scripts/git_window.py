"""Read a local revision window without fetching, switching branches or staging."""
import os
import re
import subprocess

SCOPE = ['--', '.', ':(exclude).project-insight']
SHA = re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})')
LIMIT = 150
class GitUnavailable(Exception):
    pass

def inspect(root, before, details=False):
    # Avoid inherited repository redirection and partial clone lazy fetches.
    env = {k:v for k,v in os.environ.items() if k not in {
        'GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR',
        'GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_PREFIX'}}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1',
               GIT_NO_REPLACE_OBJECTS='1', GIT_ALLOW_PROTOCOL='', LC_ALL='C')
    def git(*args, optional=False):
        result = subprocess.run(['git','--no-pager','-c','core.fsmonitor=false',
            '-c','core.hooksPath=/dev/null','-c','log.showSignature=false',*args],
            cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=45, check=False)
        if result.returncode:
            if optional: return None
            raise GitUnavailable()
        return result.stdout.decode('utf-8','replace').rstrip('\n')

    prev = before or {}
    base = (prev.get('commit') or '').lower()
    if not SHA.fullmatch(base): base = None
    report = dict(base=base, base_time=prev.get('timestamp'), head=None, branch=None,
                  dirty=None, prior_dirty=prev.get('dirty'), warnings=[])
    def end(kind, text):
        report.update(kind=kind, message=text)
        return report
    try:
        if git('rev-parse','--is-inside-work-tree',optional=True) != 'true':
            return end('nogit','未偵測到可讀取的 Git 工作區，請依目前檔案分析。')
        head=git('rev-parse','--verify','HEAD^{commit}',optional=True)
        report.update(head=head, branch=git('symbolic-ref','--short','-q','HEAD',optional=True))
        if git('rev-parse','--is-shallow-repository') == 'true':
            report['warnings'].append('此為淺層複製，可見的歷史可能不完整。')
        local=git('status','--porcelain=v1','-z','--untracked-files=all',
                  '--no-renames','--ignore-submodules=all',*SCOPE)
        paths=[line for line in local.split('\0') if line]
        report.update(dirty=bool(paths), local_count=len(paths))
        if details: report['local_paths']=paths[:LIMIT]
        if paths: report['warnings'].append('目前有未提交的檔案，已與提交歷史分開計算。')
        if before and prev.get('dirty') is not False:
            report['warnings'].append('上次工作區有未提交變更或狀態不明，提交差異無法還原當時的完整檔案。')
        if not head: return end('unborn','沒有可讀取的 HEAD，請依目前檔案分析。')
        if not base: return end('initial','建立本次分析基準。上次沒有可用的 Git 提交。')
        if head == base:
            report.update(count=0, net_count=0, commits=[])
            return end('same','提交位置未變，仍需核對工作區及上次的分析。')
        if git('cat-file','-t',base,optional=True) != 'commit':
            return end('missing','本機找不到上次提交，無法完整追溯。請重新檢視目前的程式碼。')
        common=git('merge-base',base,head,optional=True)
        if not common:
            return end('unrelated','找不到共同祖先，無法將兩次分析當作連續迭代。')
        if common != base:
            report['common']=common
            if common == head:
                return end('rewound','目前位置早於上次提交。請按目前版本重新分析。')
            return end('diverged','兩次提交已分岔，可能切換分支或改寫了歷史。請重新分析目前版本。')
        span=base+'..'+head
        # Do not use the endpoint diff to select commits: it misses reverted changes.
        ordering=['--full-history','--topo-order',span,*SCOPE]
        count=int(git('rev-list','--count',*ordering))
        def rows(offset, limit):
            raw=git('log','--no-color','--no-decorate','--no-notes',
                    '--format=%H%x09%cs','--skip='+str(offset),'-n',str(limit),*ordering)
            items=[]
            for line in raw.splitlines():
                sha,day=line.split('\t')
                if not SHA.fullmatch(sha): raise GitUnavailable()
                items.append(dict(sha=sha,date=day))
            return items
        records=rows(0,LIMIT if count<=LIMIT else LIMIT//2)
        if count>LIMIT:
            records.extend(rows(count-LIMIT//2,LIMIT//2))
            report['warnings'].append('提交清單僅列出頭尾各 75 筆。中段需按範圍檢視。')
        if len(records)!=min(count,LIMIT): raise GitUnavailable()
        names=git('diff','--no-ext-diff','--no-textconv','--name-only','--no-renames',
                  '-z',base,head,*SCOPE)
        changed=[p for p in names.split('\0') if p]
        if details: report['net_paths']=changed[:LIMIT]
        report.update(count=count, net_count=len(changed), commits=records[::-1])
        return end('forward','依提交關係追蹤其間變化，檔案數按首尾版本的淨差異計算。')
    except (GitUnavailable, OSError, ValueError, subprocess.TimeoutExpired):
        return end('incomplete','本機 Git 查詢失敗或逾時。請重新檢視相關程式碼，歷史不完整。')

def check_milestones(root, window, milestones):
    if not milestones: return
    if window.get('kind')!='forward':
        raise ValueError('No continuous range. Clear iterations and recheck the current project.')
    known={x['sha'] for x in window['commits']}
    for item in milestones:
        for sha in item['commits']:
            if sha in known: continue
            if window['count']<=LIMIT: raise ValueError('Unknown commit in iterations: '+sha)
            # Check a cited commit in the omitted middle without reading messages.
            env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='',GIT_NO_REPLACE_OBJECTS='1',GIT_OPTIONAL_LOCKS='0')
            for key in ['GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_PREFIX']:
                env.pop(key,None)
            def ancestor(rev):
                p=subprocess.run(['git','merge-base','--is-ancestor',sha,rev],cwd=root,env=env,
                     timeout=45,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                return p.returncode
            if ancestor(window['head'])!=0 or ancestor(window['base'])!=1:
                raise ValueError('Commit outside the report interval: '+sha)
            known.add(sha)
