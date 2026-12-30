"""Single-session launcher. Offline catalog checks never change the host or create a model request."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

MODEL="gpt-6.3-astra"
EFFORT="max"
EFFORTS=(EFFORT,"persistent","ultra")
DEFAULT_TASK="按当前参考图的比例、姿态和关键特征在 Blender 制作可编辑的角色。先核对白模，按我的交付要求继续。"

def resolve_cli():
    """Prefer the executable. Windows npm shims require a direct Node argv to keep prompts literal."""
    exe=shutil.which("codex.exe") if os.name=="nt" else shutil.which("codex")
    if exe:return [exe]
    if os.name=="nt":
        shim=shutil.which("codex.cmd")
        node=shutil.which("node.exe")
        if shim and node:
            script=Path(shim).resolve().parent/'node_modules'/'@openai'/'codex'/'bin'/'codex.js'
            if script.is_file():return [node,str(script)]
    return []

def prefix(executable):
    return list(executable) if isinstance(executable,(tuple,list)) else [str(executable)]

def local_model(executable,effort=EFFORT):
    proc=subprocess.run(prefix(executable)+["debug","models","--bundled"],capture_output=True,timeout=25,check=False)
    if proc.returncode:
        raise ValueError("This Codex CLI cannot verify its local model catalog. Update it, or use the desktop model picker.")
    catalog=json.loads(proc.stdout.decode("utf-8-sig"))
    models=catalog.get("models",[]) if isinstance(catalog,dict) else catalog
    for item in models:
        if item.get("slug")==MODEL:
            levels=[v["effort"] if isinstance(v,dict) else v for v in item.get("supported_reasoning_levels",[])]
            if effort not in levels:
                raise ValueError(f"{MODEL} does not list {effort} in this client. No automatic fallback.")
            return levels
    raise ValueError(f"{MODEL} is missing from this client's local catalog. No automatic fallback.")

def arguments(exe,folder,task,pictures,effort=EFFORT):
    skill=Path(__file__).resolve().parents[3]/"SKILL.md"
    if not skill.is_file():raise FileNotFoundError("Install the complete Skill directory first.")
    if folder==skill.parent or skill.parent in folder.parents:
        raise ValueError("Choose a writable project directory outside the installed skill with --workdir.")
    cmd=prefix(exe)+["--model",MODEL,"-c",'model_reasoning_effort="'+effort+'"',"--cd",str(folder)]
    for picture in pictures:
        f=picture.expanduser().resolve(strict=True)
        if not f.is_file() or f.suffix.lower() not in (".png",".jpg",".jpeg",".webp"):
            raise ValueError("Choose a local PNG, JPEG or WebP.")
        cmd+=["--image",str(f)]
    # Put the prompt after -- so --image cannot consume it as an extra file.
    prompt=f"使用 $blender-character-forge（本地说明 {skill}）。{task}"
    return cmd+["--",prompt]

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true',help='only inspect the local model catalog')
    mode.add_argument('--plan',action='store_true',help='print argument list without opening a session')
    mode.add_argument('--start',action='store_true',help='human-invoked interactive session, using the normal account & approval settings')
    p.add_argument('--effort',choices=EFFORTS,
                   help='check defaults to ultra. Explicit interactive launches and plans retain max unless specified.')
    p.add_argument('--workdir',type=Path,default=Path.cwd())
    p.add_argument('--task',default=DEFAULT_TASK)
    p.add_argument('--image',type=Path,action='append',default=[])
    a=p.parse_args(argv)
    if a.effort is None:a.effort="ultra" if a.check else EFFORT
    exe=resolve_cli()
    if not exe:
        raise FileNotFoundError("Codex CLI not found. Select GPT-6.3 Astra and maximum reasoning manually in a supported desktop app.")
    levels=local_model(exe,a.effort)
    print(f"Catalog OK: {MODEL} / {a.effort}  ({', '.join(levels)})",flush=True)
    print("Local capability only. Account access and the active session are not inferred.",flush=True)
    if a.check:return 0
    folder=a.workdir.expanduser().resolve(strict=True)
    if not folder.is_dir():raise ValueError("--workdir must be a directory")
    cmd=arguments(exe,folder,a.task,a.image,a.effort)
    if a.plan:
        print(json.dumps(cmd,ensure_ascii=False))
        return 0
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Use --start from your own interactive terminal.")
    return subprocess.call(cmd,cwd=folder)

def entry(argv):
    try:
        result=main(argv)
        if result:raise SystemExit(result)
    except (ValueError,OSError,subprocess.SubprocessError,KeyError) as exc:
        raise ValueError(str(exc)) from exc

if __name__=='__main__':
    try:
        entry(sys.argv[1:])
    except ValueError as exc:
        print("ERROR",exc,file=sys.stderr)
        raise SystemExit(2)
