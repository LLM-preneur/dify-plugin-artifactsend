"""Installs the packaged plugin in a real, freshly started Dify and uses it as a person would: a wrong key is refused, a
right one is saved, and a workflow shares a page, makes a link for one person and reads the report.

    python ci/dify.py http://localhost plugin.difypkg
"""

import base64
import json
import sys
import time

import requests

base, package = sys.argv[1].rstrip("/") + "/console/api", sys.argv[2]
PROVIDER = "artifactsend/artifactsend/artifactsend"
KEY = "as_test_key_for_ci"
s = requests.Session()


def call(method, path, ok=(200, 201), **kw):
    r = s.request(method, base + path, timeout=120, **kw)
    if ok and r.status_code not in ok:
        sys.exit(f"{method} {path} answered {r.status_code}: {r.text[:800]}")
    return r


password = "Ci-" + base64.b32encode(str(time.time_ns()).encode()).decode()[:14] + "9a"
for _ in range(120):
    try:
        if s.get(base + "/setup", timeout=5).status_code == 200:
            break
    except requests.RequestException:
        pass
    time.sleep(5)
call("POST", "/setup", json={"email": "dana@example.com", "name": "Dana", "password": password})
call("POST", "/login", json={"email": "dana@example.com", "password": base64.b64encode(password.encode()).decode(), "remember_me": True})
s.headers["X-CSRF-Token"] = next(c.value for c in s.cookies if "csrf" in c.name)
print("signed in to Dify", call("GET", "/version", ok=None, params={"current_version": "0"}).text[:120])

with open(package, "rb") as f:
    up = call("POST", "/workspaces/current/plugin/upload/pkg", files={"pkg": (package.split("/")[-1], f)}).json()
uid = up["unique_identifier"]
task = call("POST", "/workspaces/current/plugin/install/pkg", json={"plugin_unique_identifiers": [uid]}).json()
for _ in range(120):
    if task.get("all_installed"):
        break
    t = call("GET", f"/workspaces/current/plugin/tasks/{task['task_id']}").json()["task"]
    if t["status"] == "success":
        break
    if t["status"] == "failed":
        sys.exit("install failed: " + json.dumps(t)[:1500])
    time.sleep(5)
else:
    sys.exit("install did not finish")
print("installed", uid)

tools = call("GET", f"/workspaces/current/tool-provider/builtin/{PROVIDER}/tools").json()
print("tools", [t["name"] for t in tools])
assert len(tools) == 6

add = f"/workspaces/current/tool-provider/builtin/{PROVIDER}/add"
bad = call("POST", add, ok=None, json={"credentials": {"api_key": "as_wrong"}, "type": "api-key", "name": "Wrong"})
print("a wrong key", bad.status_code, bad.text[-420:])
assert bad.status_code >= 400
call("POST", add, json={"credentials": {"api_key": KEY}, "type": "api-key", "name": "ArtifactSend"})
creds = call("GET", f"/workspaces/current/tool-provider/builtin/{PROVIDER}/credentials").json()
assert KEY not in json.dumps(creds), "Dify shows the key hidden"
print("key saved")


def tool(node, tool_name, label, /, **params):
    return {"id": node, "type": "custom", "data": {
        "type": "tool", "title": label, "provider_id": PROVIDER, "provider_name": PROVIDER, "provider_type": "builtin",
        "plugin_unique_identifier": uid, "tool_name": tool_name, "tool_label": label, "tool_configurations": {}, "tool_node_version": "2",
        "tool_parameters": {k: {"type": "mixed", "value": v} for k, v in params.items()}}}


nodes = [
    {"id": "start", "type": "custom", "data": {"type": "start", "title": "Start", "variables": [
        {"variable": "notes", "label": "notes", "type": "paragraph", "required": True, "max_length": 5000, "options": []}]}},
    tool("share", "share_content", "Share Content", content="{{#start.notes#}}", title="Weekly report"),
    tool("person", "link_for_person", "Link for One Person", link="{{#share.id#}}", name="Dana", email="dana@example.com"),
    tool("report", "link_report", "Link Report", link="{{#share.id#}}"),
    {"id": "end", "type": "custom", "data": {"type": "end", "title": "End", "outputs": [
        {"variable": "url", "value_selector": ["share", "url"]}, {"variable": "for_dana", "value_selector": ["person", "url"]},
        {"variable": "report", "value_selector": ["report", "text"]}, {"variable": "readers", "value_selector": ["report", "readers"]}]}},
]
ids = [n["id"] for n in nodes]
kinds = {n["id"]: n["data"]["type"] for n in nodes}
edges = [{"id": f"{a}-{b}", "source": a, "sourceHandle": "source", "target": b, "targetHandle": "target", "type": "custom",
          "data": {"sourceType": kinds[a], "targetType": kinds[b]}} for a, b in zip(ids, ids[1:])]
for i, n in enumerate(nodes):
    n.update(position={"x": 80 + 300 * i, "y": 280}, width=244, height=54, sourcePosition="right", targetPosition="left")
dsl = {"version": "0.4.0", "kind": "app", "app": {"name": "Weekly report", "mode": "workflow", "icon": "📄", "icon_background": "#FFFFFF", "description": ""},
       "workflow": {"graph": {"nodes": nodes, "edges": edges, "viewport": {"x": 0, "y": 0, "zoom": 1}}, "features": {}, "environment_variables": [], "conversation_variables": []}}
got = call("POST", "/apps/imports", ok=(200, 202), json={"mode": "yaml-content", "yaml_content": json.dumps(dsl, ensure_ascii=False)}).json()
if got["status"] == "pending":
    got = call("POST", f"/apps/imports/{got['id']}/confirm").json()
print("workflow imported", got["status"])
run = call("POST", f"/apps/{got['app_id']}/workflows/draft/run", stream=True, json={"inputs": {"notes": "# Weekly report\n\nSales are up."}})
end = None
for line in run.iter_lines():
    if line.startswith(b"data:"):
        e = json.loads(line[5:])
        if e["event"] == "node_finished":
            print("step", e["data"]["title"], e["data"]["status"], (e["data"].get("error") or "")[:400])
        if e["event"] == "workflow_finished":
            end = e["data"]
print(json.dumps(end.get("outputs"), indent=1)[:2500])
assert end["status"] == "succeeded", end.get("error")
o = end["outputs"]
assert o["url"].startswith("https://artifactsend.com/d/") and o["for_dana"] != o["url"] and "dana@example.com" in o["report"]
print("OK")
