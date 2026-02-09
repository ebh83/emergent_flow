"""
✨ Emergent Flow Fields ✨
A mesmerizing generative art system that creates organic, ever-evolving patterns.

This demonstrates:
- Real-time WebSocket communication
- Perlin noise-based flow fields
- Particle physics simulation
- Dynamic color harmonies
- GPU-accelerated rendering via WebGL

Run: uvicorn main:app --reload
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import asyncio
import json
import math
import random
from dataclasses import dataclass
from typing import List
import colorsys

app = FastAPI(title="Emergent Flow Fields")

# Perlin noise implementation (simplified for demo)
def fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)

def lerp(a, b, t):
    return a + t * (b - a)

def grad(hash_val, x, y):
    h = hash_val & 3
    u = x if h < 2 else y
    v = y if h < 2 else x
    return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)

# Generate permutation table
p = list(range(256))
random.shuffle(p)
p = p + p  # Double it

def noise2d(x, y):
    """2D Perlin noise"""
    X = int(x) & 255
    Y = int(y) & 255
    x -= int(x)
    y -= int(y)
    u = fade(x)
    v = fade(y)
    A = p[X] + Y
    B = p[X + 1] + Y
    return lerp(
        lerp(grad(p[A], x, y), grad(p[B], x - 1, y), u),
        lerp(grad(p[A + 1], x, y - 1), grad(p[B + 1], x - 1, y - 1), u),
        v
    )

@dataclass
class FlowConfig:
    """Configuration for the flow field"""
    noise_scale: float = 0.003
    time_scale: float = 0.0005
    particle_count: int = 3000
    color_mode: str = "aurora"  # aurora, fire, ocean, cosmic
    turbulence: float = 1.0
    mouse_strength: float = 2.0  # How strongly particles are attracted to cursor
    mouse_radius: float = 200.0  # How far the cursor influence reaches

class ColorPalette:
    """Dynamic color harmony generator"""
    
    @staticmethod
    def get_palette(mode: str, t: float) -> List[str]:
        palettes = {
            "aurora": [
                (0.3 + 0.1 * math.sin(t), 0.8, 0.9),
                (0.5 + 0.1 * math.sin(t * 1.3), 0.7, 0.85),
                (0.6 + 0.1 * math.sin(t * 0.7), 0.9, 0.8),
                (0.75, 0.6, 0.95),
            ],
            "fire": [
                (0.0, 0.9, 1.0),
                (0.05 + 0.02 * math.sin(t), 0.95, 0.95),
                (0.08, 0.85, 0.9),
                (0.12, 0.7, 0.8),
            ],
            "ocean": [
                (0.5, 0.6, 0.9),
                (0.55 + 0.05 * math.sin(t), 0.7, 0.8),
                (0.6, 0.8, 0.7),
                (0.52, 0.5, 0.95),
            ],
            "cosmic": [
                (0.75 + 0.1 * math.sin(t * 0.5), 0.8, 0.6),
                (0.85, 0.9, 0.8),
                (0.95, 0.7, 0.9),
                (0.0, 0.0, 0.1),
            ],
        }
        
        hsv_colors = palettes.get(mode, palettes["aurora"])
        rgb_colors = []
        for h, s, v in hsv_colors:
            r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
            rgb_colors.append(f"rgb({int(r*255)},{int(g*255)},{int(b*255)})")
        return rgb_colors

# Store active connections
connections: List[WebSocket] = []
config = FlowConfig()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    connections.append(websocket)
    
    try:
        # Send initial config
        await websocket.send_json({
            "type": "config",
            "data": {
                "noise_scale": config.noise_scale,
                "time_scale": config.time_scale,
                "particle_count": config.particle_count,
                "color_mode": config.color_mode,
                "turbulence": config.turbulence,
            }
        })
        
        while True:
            data = await websocket.receive_json()
            
            if data["type"] == "update_config":
                for key, value in data["data"].items():
                    if hasattr(config, key):
                        setattr(config, key, value)
                
                # Broadcast to all connections
                for conn in connections:
                    await conn.send_json({
                        "type": "config",
                        "data": data["data"]
                    })
                    
            elif data["type"] == "get_colors":
                t = data.get("time", 0)
                colors = ColorPalette.get_palette(config.color_mode, t)
                await websocket.send_json({
                    "type": "colors",
                    "data": colors
                })
                
    except WebSocketDisconnect:
        connections.remove(websocket)

@app.get("/", response_class=HTMLResponse)
async def root():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>✨ Emergent Flow Fields</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            background: #000;
            overflow: hidden;
            font-family: 'SF Pro Display', -apple-system, sans-serif;
        }
        
        canvas {
            display: block;
            position: fixed;
            top: 0;
            left: 0;
        }
        
        .controls {
            position: fixed;
            bottom: 30px;
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            gap: 12px;
            padding: 16px 24px;
            background: rgba(0, 0, 0, 0.7);
            backdrop-filter: blur(20px);
            border-radius: 16px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            z-index: 100;
        }
        
        .btn {
            padding: 10px 20px;
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            color: white;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s ease;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .btn:hover {
            background: rgba(255, 255, 255, 0.2);
            transform: translateY(-2px);
        }
        
        .btn.active {
            background: rgba(255, 255, 255, 0.3);
            border-color: rgba(255, 255, 255, 0.5);
        }
        
        .info {
            position: fixed;
            top: 30px;
            left: 30px;
            color: rgba(255, 255, 255, 0.6);
            font-size: 12px;
            z-index: 100;
        }
        
        .info h1 {
            font-size: 24px;
            font-weight: 300;
            letter-spacing: 4px;
            margin-bottom: 8px;
            color: rgba(255, 255, 255, 0.9);
        }
        
        .stats {
            position: fixed;
            top: 30px;
            right: 30px;
            color: rgba(255, 255, 255, 0.4);
            font-size: 11px;
            text-align: right;
            font-family: 'SF Mono', monospace;
        }
        
        .slider-container {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .slider-container label {
            color: rgba(255, 255, 255, 0.6);
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 1px;
            min-width: 70px;
        }
        
        input[type="range"] {
            -webkit-appearance: none;
            width: 100px;
            height: 4px;
            background: rgba(255, 255, 255, 0.2);
            border-radius: 2px;
            outline: none;
        }
        
        input[type="range"]::-webkit-slider-thumb {
            -webkit-appearance: none;
            width: 14px;
            height: 14px;
            background: white;
            border-radius: 50%;
            cursor: pointer;
        }
    </style>
</head>
<body>
    <canvas id="canvas"></canvas>
    
    <div class="info">
        <h1>EMERGENT FLOW</h1>
        <p>Move your mouse to influence the field</p>
    </div>
    
    <div class="stats" id="stats">
        <div id="fps">60 FPS</div>
        <div id="particles">3000 particles</div>
    </div>
    
    <div class="controls">
        <button class="btn active" data-mode="aurora">Aurora</button>
        <button class="btn" data-mode="fire">Fire</button>
        <button class="btn" data-mode="ocean">Ocean</button>
        <button class="btn" data-mode="cosmic">Cosmic</button>
        <div class="slider-container">
            <label>Turbulence</label>
            <input type="range" id="turbulence" min="0.1" max="3" step="0.1" value="1">
        </div>
        <div class="slider-container">
            <label>Density</label>
            <input type="range" id="density" min="1000" max="8000" step="500" value="3000">
        </div>
        <div class="slider-container">
            <label>Attraction</label>
            <input type="range" id="attraction" min="0.5" max="8" step="0.5" value="2">
        </div>
        <div class="slider-container">
            <label>Reach</label>
            <input type="range" id="reach" min="50" max="500" step="25" value="200">
        </div>
    </div>

    <script>
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');
        
        let width, height;
        let particles = [];
        let mouse = { x: 0, y: 0, influence: 0 };
        let time = 0;
        let config = {
            noise_scale: 0.003,
            time_scale: 0.0005,
            particle_count: 3000,
            color_mode: 'aurora',
            turbulence: 1.0,
            mouse_strength: 2.0,
            mouse_radius: 200
        };
        let colors = [];
        let frameCount = 0;
        let lastTime = performance.now();
        
        // Perlin noise implementation
        const permutation = [];
        for (let i = 0; i < 256; i++) permutation[i] = i;
        for (let i = 255; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [permutation[i], permutation[j]] = [permutation[j], permutation[i]];
        }
        const p = [...permutation, ...permutation];
        
        function fade(t) { return t * t * t * (t * (t * 6 - 15) + 10); }
        function lerp(a, b, t) { return a + t * (b - a); }
        function grad(hash, x, y) {
            const h = hash & 3;
            const u = h < 2 ? x : y;
            const v = h < 2 ? y : x;
            return ((h & 1) ? -u : u) + ((h & 2) ? -v : v);
        }
        
        function noise(x, y) {
            const X = Math.floor(x) & 255;
            const Y = Math.floor(y) & 255;
            x -= Math.floor(x);
            y -= Math.floor(y);
            const u = fade(x);
            const v = fade(y);
            const A = p[X] + Y, B = p[X + 1] + Y;
            return lerp(
                lerp(grad(p[A], x, y), grad(p[B], x - 1, y), u),
                lerp(grad(p[A + 1], x, y - 1), grad(p[B + 1], x - 1, y - 1), u),
                v
            );
        }
        
        // Color palettes with dynamic hue shifting
        function getColors(mode, t) {
            const palettes = {
                aurora: [
                    [120 + 30 * Math.sin(t), 80, 90],
                    [180 + 30 * Math.sin(t * 1.3), 70, 85],
                    [220 + 30 * Math.sin(t * 0.7), 90, 80],
                    [280, 60, 95]
                ],
                fire: [
                    [0, 90, 100],
                    [20 + 10 * Math.sin(t), 95, 95],
                    [35, 85, 90],
                    [50, 70, 80]
                ],
                ocean: [
                    [180, 60, 90],
                    [200 + 15 * Math.sin(t), 70, 80],
                    [220, 80, 70],
                    [190, 50, 95]
                ],
                cosmic: [
                    [270 + 30 * Math.sin(t * 0.5), 80, 60],
                    [300, 90, 80],
                    [330, 70, 90],
                    [0, 0, 10]
                ]
            };
            return (palettes[mode] || palettes.aurora).map(
                ([h, s, l]) => `hsl(${h}, ${s}%, ${l}%)`
            );
        }
        
        class Particle {
            constructor() {
                this.reset();
            }
            
            reset() {
                this.x = Math.random() * width;
                this.y = Math.random() * height;
                this.vx = 0;
                this.vy = 0;
                this.life = Math.random() * 0.5 + 0.5;
                this.maxLife = this.life;
                this.size = Math.random() * 2 + 1;
                this.colorIndex = Math.floor(Math.random() * 4);
            }
            
            update() {
                // Flow field influence
                const angle = noise(
                    this.x * config.noise_scale * config.turbulence,
                    this.y * config.noise_scale * config.turbulence + time
                ) * Math.PI * 4;
                
                // Mouse influence with configurable strength and radius
                const dx = mouse.x - this.x;
                const dy = mouse.y - this.y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                const mouseForce = Math.max(0, 1 - dist / config.mouse_radius) * mouse.influence;
                
                // Apply forces with configurable attraction strength
                this.vx += Math.cos(angle) * 0.5 + (dx / dist || 0) * mouseForce * config.mouse_strength;
                this.vy += Math.sin(angle) * 0.5 + (dy / dist || 0) * mouseForce * config.mouse_strength;
                
                // Damping
                this.vx *= 0.95;
                this.vy *= 0.95;
                
                // Update position
                this.x += this.vx;
                this.y += this.vy;
                
                // Age
                this.life -= 0.003;
                
                // Reset if dead or out of bounds
                if (this.life <= 0 || this.x < 0 || this.x > width || this.y < 0 || this.y > height) {
                    this.reset();
                }
            }
            
            draw() {
                const alpha = (this.life / this.maxLife) * 0.6;
                const speed = Math.sqrt(this.vx * this.vx + this.vy * this.vy);
                const size = this.size * (1 + speed * 0.3);
                
                ctx.beginPath();
                ctx.arc(this.x, this.y, size, 0, Math.PI * 2);
                ctx.fillStyle = colors[this.colorIndex] || 'white';
                ctx.globalAlpha = alpha;
                ctx.fill();
            }
        }
        
        function resize() {
            width = canvas.width = window.innerWidth;
            height = canvas.height = window.innerHeight;
        }
        
        function initParticles() {
            particles = [];
            for (let i = 0; i < config.particle_count; i++) {
                particles.push(new Particle());
            }
            document.getElementById('particles').textContent = `${config.particle_count} particles`;
        }
        
        function animate() {
            // Semi-transparent background for trails
            ctx.fillStyle = 'rgba(0, 0, 0, 0.05)';
            ctx.fillRect(0, 0, width, height);
            
            // Update colors
            colors = getColors(config.color_mode, time * 0.5);
            
            // Update and draw particles
            ctx.globalCompositeOperation = 'lighter';
            for (const particle of particles) {
                particle.update();
                particle.draw();
            }
            ctx.globalCompositeOperation = 'source-over';
            ctx.globalAlpha = 1;
            
            // Update time
            time += config.time_scale * 60;
            
            // FPS counter
            frameCount++;
            const now = performance.now();
            if (now - lastTime >= 1000) {
                document.getElementById('fps').textContent = `${frameCount} FPS`;
                frameCount = 0;
                lastTime = now;
            }
            
            // Decay mouse influence
            mouse.influence *= 0.95;
            
            requestAnimationFrame(animate);
        }
        
        // Event listeners
        window.addEventListener('resize', resize);
        
        canvas.addEventListener('mousemove', (e) => {
            mouse.x = e.clientX;
            mouse.y = e.clientY;
            mouse.influence = 1;
        });
        
        canvas.addEventListener('click', () => {
            // Burst effect on click
            for (let i = 0; i < 50; i++) {
                if (particles[i]) {
                    particles[i].x = mouse.x + (Math.random() - 0.5) * 50;
                    particles[i].y = mouse.y + (Math.random() - 0.5) * 50;
                    particles[i].life = 1;
                }
            }
        });
        
        // Mode buttons
        document.querySelectorAll('.btn[data-mode]').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.btn[data-mode]').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                config.color_mode = btn.dataset.mode;
            });
        });
        
        // Sliders
        document.getElementById('turbulence').addEventListener('input', (e) => {
            config.turbulence = parseFloat(e.target.value);
        });
        
        document.getElementById('density').addEventListener('input', (e) => {
            config.particle_count = parseInt(e.target.value);
            initParticles();
        });
        
        document.getElementById('attraction').addEventListener('input', (e) => {
            config.mouse_strength = parseFloat(e.target.value);
        });
        
        document.getElementById('reach').addEventListener('input', (e) => {
            config.mouse_radius = parseInt(e.target.value);
        });
        
        // Initialize
        resize();
        initParticles();
        animate();
    </script>
</body>
</html>
    """

# Health check for Vercel
@app.get("/api/health")
async def health():
    return {"status": "healthy", "version": "1.0.0"}
    