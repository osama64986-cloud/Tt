"""Export design modules to geometry + textures and render a preview sheet (front, side, back).

    python3 tools/preview_sheet.py design/npc_story.py docs/previews/npc.png [only1,only2]
Needs: pip install pillow; cd tools/preview && npm install (three.js); Playwright with Chromium."""
import importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import models  # noqa: E402


def main(src, out, only=None):
    spec = importlib.util.spec_from_file_location("design_mod", src)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(src)))
    spec.loader.exec_module(mod)
    rp = tempfile.mkdtemp(prefix="osama_rp_")
    os.makedirs(f"{rp}/models/entity"); os.makedirs(f"{rp}/textures/entity")
    forms = []
    for ch, fl in mod.FORMS.items():
        if only and ch not in only:
            continue
        for f in fl:
            geo, img, _ = models.export(mod.build(ch, f), f"geometry.osama.{ch}_{f}")
            json.dump(geo, open(f"{rp}/models/entity/{ch}_{f}.geo.json", "w"))
            os.makedirs(f"{rp}/textures/entity/{ch}", exist_ok=True)
            img.save(f"{rp}/textures/entity/{ch}/{f}.png")
            forms.append([ch, f, f])
    fj = os.path.join(rp, "forms.json")
    json.dump(forms, open(fj, "w"))
    env = dict(os.environ, FORMS_JSON=fj)
    subprocess.run(["node", os.path.join(HERE, "preview", "render.cjs"), rp, os.path.abspath(out)], check=True, env=env)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
