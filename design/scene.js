import * as T from "three";
const host = document.querySelector("#glass"),
  button = document.querySelector("#pause");
function mount() {
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("webgl2", { alpha: true, antialias: true });
  if (!context) return;
  const renderer = new T.WebGLRenderer({
    canvas,
    context,
    alpha: true,
    antialias: true,
  });
  renderer.setPixelRatio(Math.min(1.7, devicePixelRatio));
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(32, 1, 0.1, 80);
  const root = new T.Group();
  scene.add(root);
  const sheets = [];
  function page(title, num, count, total, index) {
    const c = document.createElement("canvas");
    c.width = 1024;
    c.height = 640;
    const g = c.getContext("2d");
    const fill = g.createLinearGradient(0, 0, 980, 640);
    fill.addColorStop(0, "#4689da");
    fill.addColorStop(0.38, "#143e84");
    fill.addColorStop(1, "#0c204b");
    g.fillStyle = fill;
    g.fillRect(0, 0, 1024, 640);
    g.strokeStyle = "#7edfff";
    g.lineWidth = 5;
    g.strokeRect(4, 4, 1016, 632);
    g.fillStyle = "#ceeaff";
    g.font = "bold 54px Arial";
    g.fillText(title, 62, 107);
    g.font = "32px monospace";
    g.fillText(num, 650, 103);
    for (let i = 0; i < 5; i++) {
      g.fillStyle = "rgba(163,218,255,.52)";
      g.fillRect(65, 180 + i * 48, [370, 290, 450, 320, 230][i], 13);
    }
    g.fillStyle = "#8ecbff";
    g.font = "29px monospace";
    g.fillText("QUANTITY", 679, 218);
    g.fillStyle = "white";
    g.font = "bold 106px Arial";
    g.fillText(count, 676, 338);
    g.fillStyle = "#8acfff33";
    g.fillRect(60, 439, 904, 141);
    g.fillStyle = "#e2f5ff";
    g.font = "38px Arial";
    g.fillText("Rheinwerk", 88, 526);
    g.textAlign = "right";
    g.font = "bold 58px Arial";
    g.fillStyle = index === 2 ? "#ffbf57" : "#dbf7ff";
    g.fillText(total, 929, 534);
    const map = new T.CanvasTexture(c);
    map.colorSpace = T.SRGBColorSpace;
    map.anisotropy = 4;
    const sheet = new T.Group(),
      geo = new T.BoxGeometry(4.5, 0.085, 2.81);
    const glass = new T.MeshBasicMaterial({
      color: 0x168afa,
      transparent: true,
      opacity: 0.58,
    });
    const print = new T.MeshBasicMaterial({
      map,
      transparent: true,
      opacity: 0.89,
    });
    const body = new T.Mesh(geo, [glass, glass, print, glass, glass, glass]);
    sheet.add(body);
    sheet.add(
      new T.LineSegments(
        new T.EdgesGeometry(geo),
        new T.LineBasicMaterial({
          color: 0x8feaff,
          transparent: true,
          opacity: 0.95,
        }),
      ),
    );
    for (let s = 1; s <= 4; s++) {
      const edge = new T.Mesh(
        new T.BoxGeometry(4.5 + s * 0.015, 0.085 + s * 0.025, 2.81 + s * 0.015),
        new T.MeshBasicMaterial({
          color: 0x0d73ff,
          transparent: true,
          opacity: 0.055,
          blending: T.AdditiveBlending,
          depthWrite: false,
        }),
      );
      sheet.add(edge);
    }
    root.add(sheet);
    sheets.push(sheet);
  }
  page("Goods receipt", "GR-821", "90", "Received", 0);
  page("Purchase order", "4500001842", "100", "€10,000", 1);
  page("Invoice", "INV-2026-1042", "120", "€12,000", 2);
  const scan = new T.Mesh(
    new T.PlaneGeometry(4.52, 0.68),
    new T.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: T.AdditiveBlending,
      vertexShader:
        "varying vec2 v; void main(){v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
      fragmentShader:
        "varying vec2 v; void main(){float d=abs(v.y-.5);gl_FragColor=vec4(.19,.97,1.,exp(-d*10.)*.7+exp(-d*115.));}",
    }),
  );
  scan.rotation.x = -Math.PI / 2;
  sheets[2].add(scan);
  scan.position.y = 0.052;
  const points = [];
  for (const x of [-2.25, 2.25])
    for (const z of [-1.4, 1.4])
      for (let i = 0; i < 28; i++) points.push(x, -1 + i / 14, z);
  const geo = new T.BufferGeometry();
  geo.setAttribute("position", new T.Float32BufferAttribute(points, 3));
  root.add(
    new T.Points(
      geo,
      new T.PointsMaterial({
        color: 0x5caaff,
        size: 0.018,
        transparent: true,
        opacity: 0.6,
      }),
    ),
  );
  let time = 0,
    last = 0,
    px = 0,
    py = 0,
    visible = true,
    frame = 0;
  const media = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = media.matches;
  function paint() {
    const zoom = paused ? 0 : Math.pow(Math.max(0, Math.sin(time * 0.6)), 4);
    const distance = Math.max(9.2, 10.1 / camera.aspect) - 0.56 * zoom;
    camera.position.set(0, distance * 0.53, distance * 0.85);
    camera.lookAt(0, 0, 0);
    root.rotation.y = -0.51 + 0.075 * Math.sin(time * 0.48) + px * 0.22;
    root.rotation.x = py * 0.14;
    root.position.y = 0.05 * Math.sin(time * 1.35) - 0.08;
    sheets.forEach((s, i) => {
      s.position.y = (i - 1) * (0.99 + 0.06 * Math.sin(time * 1.3));
      s.position.x = (i - 1) * 0.15 * Math.cos(time * 0.7);
    });
    scan.position.z = Math.sin(time * 1.15) * 1.23;
    renderer.render(scene, camera);
  }
  function tick(now) {
    if (!visible || paused) return;
    if (now - last > 30) {
      time += Math.min(0.06, (now - last) / 1000);
      last = now;
      paint();
    }
    frame = requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame);
    button.textContent = paused ? "Play motion" : "Pause motion";
    paint();
    if (visible && !paused) frame = requestAnimationFrame(tick);
  }
  button.hidden = false;
  button.onclick = () => {
    paused = !paused;
    sync();
  };
  media.onchange = () => {
    paused = media.matches;
    sync();
  };
  host.onpointermove = (e) => {
    if (paused) return;
    const b = host.getBoundingClientRect();
    px = (e.clientX - b.left) / b.width - 0.5;
    py = (e.clientY - b.top) / b.height - 0.5;
  };
  host.onpointerleave = () => {
    px = py = 0;
  };
  new ResizeObserver(() => {
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    paint();
  }).observe(host);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    sync();
  }).observe(host);
  host.replaceChildren(canvas);
  sync();
}
mount();
