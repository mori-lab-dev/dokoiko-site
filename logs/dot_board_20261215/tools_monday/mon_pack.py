import sys, os
from datetime import datetime, date
from pathlib import Path
ML = sys.argv[1]
sys.path.insert(0, str(Path(ML) / "scripts"))
import marketing_common as mc
import marketing_angles as ang
import marketing_images as mi
import marketing_publish_material as pm
ang.COMMIT = False
mc.set_allow_no_denylist(True)
now = datetime.strptime(sys.argv[2], "%Y-%m-%d %H:%M").replace(tzinfo=mc.JST)
pk = pm.pack("mon", now)
print("keys", list(pk.keys()))
print("angle_notes", pk.get("angle_notes"))
for v in pk.get("variants", [])[:2]:
    print("variant", v.get("name"), "|", (v.get("text") or "")[:200].replace("\n", " / "), "| gate", v.get("gate"))
cs, why = mi.make_mon(date(2026, 12, 21))
print("make_mon:", [c["name"] for c in cs] if cs else None, "|", why)
