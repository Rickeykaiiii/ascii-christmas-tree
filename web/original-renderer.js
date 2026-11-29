const runtimeURL = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const fontURL = 'https://cdn.jsdelivr.net/npm/dejavu-fonts-ttf@2.37.3/ttf/DejaVuSansMono.ttf';

async function fetchBytes(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not load ${new URL(url).pathname} (${response.status})`);
  return new Uint8Array(await response.arrayBuffer());
}

export async function createRenderer(python, sourceURL) {
  const [, source, font] = await Promise.all([
    python.loadPackage(['numpy', 'pygame-ce']),
    fetchBytes(sourceURL),
    fetchBytes(fontURL),
  ]);
  python.FS.writeFile('/christmas_tree.py', source);
  python.FS.writeFile('/DejaVuSansMono.ttf', font);

  const render = python.runPython(`
import os
import sys
import warnings

os.environ['SDL_VIDEODRIVER'] = 'dummy'
sys.path.insert(0, '/')
import christmas_tree as original
import pygame

pygame.font.init()
scene = original.Scene(2026)
with warnings.catch_warnings():
    warnings.filterwarnings('ignore', message='None of the specified system fonts')
    renderer = original.Renderer()
renderer.font = pygame.font.Font('/DejaVuSansMono.ttf', 13)
renderer.small = pygame.font.Font('/DejaVuSansMono.ttf', 11)

def render_frame(seconds, paused):
    return pygame.image.tobytes(renderer.draw(scene, seconds, paused), 'RGBA')

render_frame
`);

  return {
    width: python.runPython('original.WIDTH'),
    height: python.runPython('original.HEIGHT'),
    draw(seconds, paused) {
      const frame = render(seconds, paused);
      const view = frame.getBuffer('u8');
      try {
        return view.data.slice();
      } finally {
        view.release();
        frame.destroy();
      }
    },
  };
}

if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) {
  const revision = new URL(import.meta.url).searchParams.get('revision');
  const sourceURL = `https://raw.githubusercontent.com/Rickeykaiiii/ascii-christmas-tree/${revision}/christmas_tree.py`;
  const init = import(`${runtimeURL}pyodide.mjs`)
    .then(({ loadPyodide }) => loadPyodide({ indexURL: runtimeURL }))
    .then(python => createRenderer(python, sourceURL));

  init.catch(error => self.postMessage({ error: error.message }));
  self.addEventListener('message', async ({ data }) => {
    try {
      const renderer = await init;
      const pixels = renderer.draw(data.time, data.paused);
      self.postMessage({ version: data.version, width: renderer.width, height: renderer.height, pixels }, [pixels.buffer]);
    } catch (error) {
      self.postMessage({ error: error.message });
    }
  });
}
