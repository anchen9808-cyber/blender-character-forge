"""Advisory check for strong fidelity. Query only the current thread's configured model and effort."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import uuid

TARGET="GPT-6.3"
MODELS=("gpt-6.3","gpt-6.3-astra")
EFFORT="ultra"
TIMEOUT=5.0


def _token(value):
    if isinstance(value,str):
        value=value.strip().lower()
        if value=="gpt-6.3 astra":return "gpt-6.3-astra"
        if re.fullmatch(r"[a-z0-9][a-z0-9._/-]{0,79}",value):return value
    return None


def assess(model=None,effort=None):
    """Only exact, known GPT-6.3 IDs qualify. Keep absent fields separate from mismatches."""
    model,effort=_token(model),_token(effort)
    actual={"model":model,"reasoningEffort":effort}
    missing=[k for k,v in actual.items() if v is None]
    different=[]
    if model is not None and model not in MODELS:different.append("model")
    if effort is not None and effort!=EFFORT:different.append("reasoningEffort")
    state="mismatch" if different else "unknown" if missing else "match"
    if state=="match":
        message=""
    else:
        names={"model":"模型","reasoningEffort":"推理强度"}
        fields="、".join(names[k] for k in missing)
        parts=[]
        if model:parts.append(f"当前模型为 {model}")
        if effort:parts.append(f"推理强度为 {effort}")
        if missing:parts.append(f"无法核实{fields}")
        detail="，".join(parts)
        message=f"强还原提示　{detail}。建议选择 {TARGET} + {EFFORT}。将沿用当前设置继续。"
    return dict(status=state,expected={"model":TARGET,"acceptedIds":list(MODELS),"reasoningEffort":EFFORT},
                actual=actual,mismatched=different,unverified=missing,message=message)


def _executable():
    # An installed app path takes precedence. Do not load a shadow executable from a work folder.
    bundled=os.environ.get("CODEX_APP_RUNTIME_CLI_PATH")
    if bundled:
        path=Path(bundled)
        if path.is_absolute() and path.name.lower() in ("codex","codex.exe") and path.is_file():
            return str(path)
    name="codex.exe" if os.name=="nt" else "codex"
    for entry in os.get_exec_path():
        folder=Path(entry)
        if not folder.is_absolute() or folder.resolve()==Path.cwd().resolve():continue
        path=folder/name
        if path.is_file() and os.access(path,os.X_OK):return str(path)
    return None


def _read_config(exe,thread_id,timeout):
    """One stdio client. No thread creation, resumption, model request or configuration write."""
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    with subprocess.Popen([exe,"app-server"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,creationflags=flags,cwd=Path.home()) as proc:
        def send(method,params=None,seq=None):
            packet={"jsonrpc":"2.0","method":method}
            if seq is not None:packet["id"]=seq
            if params is not None:packet["params"]=params
            proc.stdin.write((json.dumps(packet)+"\n").encode("utf8"))
            proc.stdin.flush()

        def receive(seq):
            while True:
                line=proc.stdout.readline(1024*1024)
                if not line or not line.endswith(b"\n"):raise ValueError("No local metadata")
                obj=json.loads(line)
                if obj.get("id")!=seq:continue
                if "error" in obj:raise ValueError("Thread metadata unavailable")
                return obj["result"]

        alarm=threading.Timer(timeout,proc.kill)
        alarm.daemon=True
        alarm.start()
        try:
            send("initialize",{"clientInfo":{"name":"forge_session_check","version":"1.0"}},1)
            receive(1)
            send("initialized")
            send("thread/read",{"threadId":thread_id,"includeTurns":False},2)
            current=receive(2)["thread"]
            if current.get("id")!=thread_id or current.get("turns"):raise ValueError("Unexpected metadata")
            return current.get("model"),current.get("reasoningEffort")
        finally:
            try:
                proc.stdin.close()
                proc.wait(timeout=0.8)
            except (OSError,subprocess.TimeoutExpired):
                if proc.poll() is None:proc.kill()
            finally:
                alarm.cancel()


def inspect():
    """Use the active Codex thread only. Never consult other chats, process command lines or defaults."""
    try:
        tid=os.environ.get("CODEX_THREAD_ID","")
        if not tid or str(uuid.UUID(tid))!=tid.lower():return assess()
        exe=_executable()
        if not exe:return assess()
        model,effort=_read_config(exe,tid,TIMEOUT)
        return assess(model,effort)
    except (OSError,TimeoutError,subprocess.SubprocessError,ValueError,KeyError,TypeError,AttributeError,RuntimeError):
        return assess()


def inform(*,as_json=False,quiet_ok=False):
    report=inspect()
    if as_json:
        print(json.dumps(report,ensure_ascii=False),flush=True)
    elif report["status"]!="match":
        print("MODEL_WARNING",report["message"],flush=True)
    elif not quiet_ok:
        print("MODEL_OK",report["actual"]["model"],report["actual"]["reasoningEffort"],flush=True)
    return report


def entry(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json",action="store_true",help="return status, current configuration and a user-facing notice")
    inform(as_json=parser.parse_args(argv).json)


if __name__=="__main__":
    entry(sys.argv[1:])
