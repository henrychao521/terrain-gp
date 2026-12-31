"""Append data_add/buildings.json (tools/fill_yonghe.py) to data/taipei.json: python3 tools/append_buildings.py [taipei.json] [buildings.json]
The entries that are there stay first and unchanged; a second run changes nothing."""
import json, sys
T, A = (sys.argv[1:] + ["data/taipei.json", "data_add/buildings.json"][len(sys.argv) - 1:])[:2]
t, a = json.load(open(T)), json.load(open(A)); n = a["after"]; c = i = 0
while c < n: c += t["bsrc"][i][0]; i += 1
assert c == n and len(t["buildings"]) >= n, "the bsrc rows do not end at entry %d" % n
t["buildings"] = t["buildings"][:n] + a["buildings"]; t["bsrc"] = t["bsrc"][:i] + a["bsrc"]; assert sum(k for k, _ in t["bsrc"]) == len(t["buildings"])
json.dump(t, open(T, "w"), ensure_ascii=False, separators=(",", ":")); print(T, len(t["buildings"]), "buildings,", len(a["buildings"]), "of them appended")
