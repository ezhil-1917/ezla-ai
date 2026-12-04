"""Small, deterministic task planner. It plans only; actions still require tools and approvals."""

from dataclasses import dataclass, asdict

@dataclass
class Step:
    title: str
    risk: str = "low"
    requires_confirmation: bool = False

def plan_task(request: str):
    text = (request or "").strip()
    if not text: return {"goal":"", "steps":[]}
    sensitive = any(w in text.lower() for w in ("send", "delete", "remove", "install", "purchase", "shutdown", "format", "overwrite"))
    steps = [Step("Understand the requested outcome"), Step("Check required files, apps and permissions"),
             Step("Prepare the proposed changes", "medium", sensitive), Step("Show the result and verify it")]
    return {"goal":text, "steps":[asdict(x) for x in steps],
            "note":"This is a plan, not an execution report. Confirm sensitive actions before running them."}
