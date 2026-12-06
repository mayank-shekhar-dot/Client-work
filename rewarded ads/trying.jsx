<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Three.js Car Racing Game</title>
  <style>
    body { margin: 0; overflow: hidden; }
  </style>
</head>
<body>
<script type="module">
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.160/build/three.module.js";

let scene = new THREE.Scene();
scene.background = new THREE.Color(0x87ceeb);

let camera = new THREE.PerspectiveCamera(75, innerWidth / innerHeight, 0.1, 1000);
camera.position.set(0, 5, 10);

let renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);

window.addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

// ☀️ Light
let light = new THREE.DirectionalLight(0xffffff, 1);
light.position.set(5, 10, 5);
scene.add(light);

// 🌍 Ground / Track
let groundGeo = new THREE.PlaneGeometry(200, 200);
let groundMat = new THREE.MeshStandardMaterial({ color: 0x333333 });
let ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
scene.add(ground);

// 🚗 Car
let car = new THREE.Group();

let body = new THREE.Mesh(
  new THREE.BoxGeometry(1.5, 0.5, 3),
  new THREE.MeshStandardMaterial({ color: 0xff0000 })
);
body.position.y = 0.5;
car.add(body);

let wheelGeo = new THREE.CylinderGeometry(0.4, 0.4, 0.5, 32);
let wheelMat = new THREE.MeshStandardMaterial({ color: 0x000000 });

function createWheel(x, z) {
  let wheel = new THREE.Mesh(wheelGeo, wheelMat);
  wheel.rotation.z = Math.PI / 2;
  wheel.position.set(x, 0.4, z);
  car.add(wheel);
}

createWheel(-0.8, 1.2);
createWheel(0.8, 1.2);
createWheel(-0.8, -1.2);
createWheel(0.8, -1.2);

scene.add(car);

// 🎮 Controls
let keys = {};
document.addEventListener("keydown", e => keys[e.key.toLowerCase()] = true);
document.addEventListener("keyup", e => keys[e.key.toLowerCase()] = false);

let speed = 0;
let maxSpeed = 0.2;
let acceleration = 0.005;
let friction = 0.98;
let turnSpeed = 0.03;

// 🎥 Camera follow
function updateCamera() {
  let relativeCameraOffset = new THREE.Vector3(0, 4, -8);
  let cameraOffset = relativeCameraOffset.applyMatrix4(car.matrixWorld);
  camera.position.lerp(cameraOffset, 0.1);
  camera.lookAt(car.position);
}

// 🔁 Game loop
function animate() {
  requestAnimationFrame(animate);

  if (keys["w"]) speed += acceleration;
  if (keys["s"]) speed -= acceleration;

  speed = THREE.MathUtils.clamp(speed, -maxSpeed, maxSpeed);
  speed *= friction;

  if (keys["a"]) car.rotation.y += turnSpeed;
  if (keys["d"]) car.rotation.y -= turnSpeed;

  car.translateZ(speed);

  updateCamera();
  renderer.render(scene, camera);
}

animate();
</script>
</body>
</html>
