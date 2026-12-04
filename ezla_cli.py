#!/usr/bin/env python3
"""ezla — command-line interface for EZLA V3 (talks to the same local data as the app).

  ezla ask "question"            ezla doctor                 ezla init --preset deep-research
  ezla agents                    ezla agent <name> "task"    ezla research "topic"
  ezla skill list|install SRC|run NAME "text"
  ezla docs index FOLDER | search "question" | ask "question"
  ezla digest                    ezla connect                ezla presets
"""
import argparse, asyncio, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ezla", description="EZLA V3 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor"); sub.add_parser("agents"); sub.add_parser("digest"); sub.add_parser("connect"); sub.add_parser("presets")
    a = sub.add_parser("ask"); a.add_argument("text", nargs="+")
    a = sub.add_parser("research"); a.add_argument("topic", nargs="+")
    a = sub.add_parser("agent"); a.add_argument("name"); a.add_argument("task", nargs="*")
    a = sub.add_parser("init"); a.add_argument("--preset", default="companion")
    a = sub.add_parser("skill"); a.add_argument("action", choices=["list", "install", "run"]); a.add_argument("args", nargs="*")
    a = sub.add_parser("docs"); a.add_argument("action", choices=["index", "search", "ask"]); a.add_argument("args", nargs="+")
    ns = ap.parse_args(argv)

    from compat.v3 import agents, skills, docs_index, doctor, digest, connectors, presets
    run = asyncio.run
    try:
        if ns.cmd == "doctor": r = run(doctor.run()); print(doctor.render(r)); return 0 if r["ok"] else 1
        if ns.cmd == "ask": print(run(agents.run_agent("simple_chat", " ".join(ns.text)))["answer"])
        elif ns.cmd == "research": print(run(agents.run_agent("deep_research", " ".join(ns.topic)))["answer"])
        elif ns.cmd == "agents":
            for x in agents.list_agents(): print(f"{x['name']:18} [{x['mode']}] {x['description']}")
        elif ns.cmd == "agent": print(run(agents.run_agent(ns.name, " ".join(ns.task)))["answer"])
        elif ns.cmd == "digest": print(run(digest.build())["text"])
        elif ns.cmd == "presets":
            for p in presets.listing(): print(f"{p['name']:16} {p['description']}")
        elif ns.cmd == "init":
            r = presets.apply(ns.preset); print(f"Preset '{r['preset']}' applied. Recommended model: {r['recommended_model']}  (ollama pull {r['recommended_model']})")
        elif ns.cmd == "connect":
            for c in connectors.status(): print(("✅ " if c["connected"] else "⚪ ") + c["name"])
        elif ns.cmd == "skill":
            if ns.action == "list":
                for s in skills.list_skills(): print(f"{s['name']:18} ({s['source']}) {s['description']}")
            elif ns.action == "install":
                src = ns.args[0]; s = run(skills.install_url(src)) if src.startswith("https://") else skills.install(src); print("Installed", s["name"])
            else: print(run(skills.run(ns.args[0], " ".join(ns.args[1:]))))
        elif ns.cmd == "docs":
            if ns.action == "index": print(docs_index.index_path(ns.args[0]))
            elif ns.action == "search":
                for h in docs_index.search(" ".join(ns.args)): print(f"{h['path']}\n  {h['snippet']}\n")
            else: print(run(agents.run_agent("doc_qa", " ".join(ns.args)))["answer"])
    except (KeyError, ValueError, PermissionError, FileNotFoundError) as e:
        print("ezla:", e, file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
