import pathlib
import re

raw = (pathlib.Path(__file__).resolve().parent.parent / "src" / "landing" / "botanicalHero.raw.js").read_text(
    encoding="utf-8"
)
raw = re.sub(r"^\s+", "", raw, flags=re.MULTILINE)

# Remove modal + mini waveform blocks
raw = re.sub(
    r"// Modal dialog events.*?// Set up WebGL Scene",
    "// Set up WebGL Scene",
    raw,
    flags=re.DOTALL,
)

header = """import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshSurfaceSampler } from "three/addons/math/MeshSurfaceSampler.js";

/**
 * Stitch pack1 WebGL hero — 66k surface dots from GLB bust.
 * Returns dispose() for route teardown.
 */
export function initBotanicalHero({
  container,
  loaderSvg,
  loaderCounter,
  loaderLabel,
  loaderPanel,
  onReady,
}) {
  let disposed = false;
  let rafId = 0;
  const cleanups = [];

  function on(el, type, fn, opts) {
    el.addEventListener(type, fn, opts);
    cleanups.push(() => el.removeEventListener(type, fn, opts));
  }

"""

# Replace DOM lookups at top
raw = raw.replace(
    "const pageRoot = document.getElementById('page-root');\n"
    "const loaderPanel = document.getElementById('loader-panel');\n"
    "const loaderCounter = document.getElementById('loader-counter');\n"
    "const loaderLabel = document.getElementById('loader-label');\n"
    "const loaderSvg = document.getElementById('loader-svg');\n",
    "",
)

# Remove duplicate imports from raw body
raw = re.sub(
    r"import \* as THREE from 'three';\s*"
    r"import \{ GLTFLoader \} from 'three/addons/loaders/GLTFLoader\.js';\s*"
    r"import \{ MeshSurfaceSampler \} from 'three/addons/math/MeshSurfaceSampler\.js';\s*",
    "",
    raw,
)

raw = raw.replace("const container = document.getElementById('stage');", "")
raw = raw.replace("// Clear out any previous canvases\n    container.innerHTML = '';", "container.innerHTML = '';")

raw = raw.replace(
    "pageRoot.setAttribute('data-phase', 'ready');",
    "onReady?.();",
)

# window listeners -> on(window,...)
raw = raw.replace("window.addEventListener('pointermove',", "on(window, 'pointermove',")
raw = raw.replace("window.addEventListener('pointerleave',", "on(window, 'pointerleave',")
raw = raw.replace("window.addEventListener('resize',", "on(window, 'resize',")

footer = """
  function dispose() {
    if (disposed) return;
    disposed = true;
    cancelAnimationFrame(rafId);
    for (const fn of cleanups) fn();
    try {
      renderer?.dispose?.();
      renderer?.forceContextLoss?.();
    } catch (_) {}
    container.innerHTML = "";
  }

  return { dispose, updateLoaderProgress };
}

"""

# Wrap renderLoop's requestAnimationFrame to track id
raw = raw.replace("requestAnimationFrame(renderLoop);", "rafId = requestAnimationFrame(renderLoop);")

# Indent body inside function (optional - raw already has 4 spaces, we need 2)
body = "\n".join(("  " + line if line.strip() else "") for line in raw.splitlines())

out = header + body + footer
out_path = pathlib.Path(__file__).resolve().parent.parent / "src" / "landing" / "botanicalHero.js"
out_path.write_text(out, encoding="utf-8")
print("wrote", out_path)