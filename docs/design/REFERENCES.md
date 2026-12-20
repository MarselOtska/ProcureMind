# Design study

[Datacore on Dribbble](https://dribbble.com/shots/27043865-Datacore-Website-for-an-API-First-AI-Platform) provided the visual reference. The three boards use a centered headline, an inset navigation bar, blue directional light, floating interface fragments and a prominent middle step. ProcureMind replaces the globe and API diagrams with a procedural three-document reconciliation scene. No Dribbble imagery is distributed.

The dark overview uses locally hosted Geist, a single blue primary action, cyan scanning light and amber for variance. The financial workspace preserves paper contrast, tabular figures and textual status labels. Three.js 0.180.0 renders the scene. The source lives in design/scene.js. Run npm ci --prefix design and npm run build --prefix design to rebuild the browser bundle. The bundled libraries and font retain their respective licenses in web/assets.

The animation pauses offscreen and follows reduced motion at startup. A static document stack replaces WebGL when unavailable. The story condenses nine stages into the hero, three investigation steps, the benchmark and a review invitation. It does not implement a continuous scroll-driven camera sequence.
