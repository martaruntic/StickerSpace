/*
    ========================================
        Author:     Dušica Tasić
        Index:      2023/0429
        Created:    14.04.2026.

        Changes:    Marta Runtić
        Date:       07.07.2026.
        Description: Implementation of the Space Invaders game.

                    v4 changes:
                    - Timers: easy 120s, normal 140s, hard 160s
                    - Faster player and alien bullets
                    - Pixelated hearts in the HUD
                    - Remaining time is added to the final score
                    - Right-click blocked during the game
                    - Canvas gets focus automatically

        Changes:    Mihajlo Sićović
        Date:       12.07.2026.
        Description: Improved scoring system.

                    v5 changes:
                    - Added a chance for a killed alien to drop an egg,
                      which grants a higher score if picked up by the user
    ========================================
*/

const fontLink = document.createElement('link');
fontLink.rel  = 'stylesheet';
fontLink.href = 'https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap';
document.head.appendChild(fontLink);


// ─── Constants ────────────────────────────────────────────────────────────────
const LIME     = 'lime';
const LIME_DIM = '#007700';
const LIME_MID = '#00bb00';
const BG       = '#000010';

const DIFFICULTIES = ['EASY', 'NORMAL', 'HARD'];
const DIFF_COLORS  = ['lime', '#ffdd00', '#ff3300'];

const DIFF_SETTINGS = [
    {
        timeLimit: 120,
        lives: 3,
        waves: [
            { alienSpeed: 50,  alienShootInterval: 2.5, bulletsPerShot: 1 },
            { alienSpeed: 75,  alienShootInterval: 2.0, bulletsPerShot: 1 },
            { alienSpeed: 100, alienShootInterval: 1.5, bulletsPerShot: 2 },
        ],
        bulletSpeed: 380,      // faster player bullets
        alienBulletMult: 0.8,  // alien bullets = bulletSpeed * 0.8
        eggDropChance: 0.1,   // 10% chance per alien kill
        eggScore: 500,
    },
    {
        timeLimit: 140,
        lives: 2,
        waves: [
            { alienSpeed: 90,  alienShootInterval: 1.8, bulletsPerShot: 1 },
            { alienSpeed: 130, alienShootInterval: 1.4, bulletsPerShot: 2 },
            { alienSpeed: 180, alienShootInterval: 1.0, bulletsPerShot: 3 },
        ],
        bulletSpeed: 440,
        alienBulletMult: 0.85,
        eggDropChance: 0.15,
        eggScore: 1000,
    },
    {
        timeLimit: 160,
        lives: 1,
        waves: [
            { alienSpeed: 140, alienShootInterval: 1.2, bulletsPerShot: 2 },
            { alienSpeed: 190, alienShootInterval: 0.9, bulletsPerShot: 3 },
            { alienSpeed: 250, alienShootInterval: 0.6, bulletsPerShot: 4 },
        ],
        bulletSpeed: 520,
        alienBulletMult: 0.9,
        eggDropChance: 0.2,
        eggScore: 2000,
    },
];

const TOTAL_WAVES = 3;

// ─── State ────────────────────────────────────────────────────────────────────
let selectedItem  = 0;
let diffIndex     = 0;
let phase         = 'title';
let rafId         = null;
let elapsed       = 0;
let lastTimestamp = null;
let startTime     = null;

// ─── Canvas ───────────────────────────────────────────────────────────────────
const canvas = document.getElementById('title-canvas');
const ctx    = canvas.getContext('2d');

function resize() { initStars(); }
window.addEventListener('load',   resize);
window.addEventListener('resize', resize);

// ─── Stars ────────────────────────────────────────────────────────────────────
let stars = [];
function initStars() {
    stars = [];
    for (let i = 0; i < 260; i++) {
        const r = Math.random();
        stars.push({
            x:     Math.random() * canvas.width,
            y:     Math.random() * canvas.height,
            size:  r < 0.04 ? 3 : r < 0.18 ? 2 : 1,
            speed: Math.random() * 45 + 8,
            phase: Math.random() * Math.PI * 2,
            tspd:  Math.random() * 2.5 + 0.8,
            color: Math.random() < 0.18 ? '#aaff88' : '#ffffff',
        });
    }
}

function drawStarsCanvas(dt) {
    stars.forEach(s => {
        const t = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(elapsed * s.tspd + s.phase));
        ctx.globalAlpha = t;
        ctx.fillStyle   = s.color;
        ctx.fillRect(Math.floor(s.x), Math.floor(s.y), s.size, s.size);
        s.y += s.speed * dt;
        if (s.y > canvas.height) { s.y = 0; s.x = Math.random() * canvas.width; }
    });
    ctx.globalAlpha = 1;
}

// ─── Title screen ─────────────────────────────────────────────────────────────
function drawTitle() {
    const cx       = canvas.width / 2;
    const cy       = canvas.height / 2;
    const fontSize = Math.round(Math.min(canvas.width * 0.07, 64));
    const titleY   = cy - 70;

    ctx.font      = `${fontSize}px "Press Start 2P", monospace`;
    ctx.textAlign = 'left';

    const stickerW = ctx.measureText('Sticker').width;
    const totalW   = stickerW + ctx.measureText('Space').width;
    const startX   = cx - totalW / 2;

    ctx.shadowColor = LIME;
    ctx.shadowBlur  = 40;
    ctx.fillStyle   = LIME;
    ctx.fillText('StickerSpace', startX, titleY);

    ctx.shadowBlur  = 14;
    ctx.fillStyle   = '#ffffff';
    ctx.fillText('Sticker', startX, titleY);
    ctx.fillStyle   = LIME;
    ctx.fillText('Space', startX + stickerW, titleY);

    ctx.shadowBlur = 0;
    ctx.textAlign  = 'center';
}

const MENU_ITEMS          = ['START GAME', 'DIFFICULTY'];
const MENU_Y_START_OFFSET = 20;
const MENU_SPACING        = 52;

function getMenuY(i) {
    return canvas.height / 2 + MENU_Y_START_OFFSET + i * MENU_SPACING;
}

function drawMenu() {
    const cx = canvas.width / 2;
    ctx.font      = '14px "Press Start 2P", monospace';
    ctx.textAlign = 'center';

    MENU_ITEMS.forEach((label, i) => {
        const y          = getMenuY(i);
        const isSelected = i === selectedItem;

        ctx.shadowColor = isSelected ? LIME : 'transparent';
        ctx.shadowBlur  = isSelected ? 16 : 0;
        ctx.fillStyle   = isSelected ? '#ffffff' : LIME_DIM;

        if (isSelected) {
            const labelW   = ctx.measureText(label).width;
            const metrics  = ctx.measureText(label);
            const ascent   = metrics.actualBoundingBoxAscent  || 10;
            const descent  = metrics.actualBoundingBoxDescent || 2;
            const textMidY = y - ascent + (ascent + descent) / 2;
            const th = ascent + descent;
            const tw = th * 0.7;
            const tx = cx - labelW / 2 - tw - 12;
            ctx.shadowBlur = 0;
            ctx.fillStyle  = '#ffffff';
            ctx.beginPath();
            ctx.moveTo(tx + tw, textMidY);
            ctx.lineTo(tx,      textMidY - th / 2);
            ctx.lineTo(tx,      textMidY + th / 2);
            ctx.closePath();
            ctx.fill();
            ctx.fillStyle   = '#ffffff';
            ctx.shadowColor = LIME;
            ctx.shadowBlur  = 16;
        }

        ctx.fillText(label, cx, y);

        if (i === 1) {
            const dLabel    = DIFFICULTIES[diffIndex];
            const dColor    = DIFF_COLORS[diffIndex];
            ctx.font        = '10px "Press Start 2P", monospace';
            ctx.fillStyle   = dColor;
            ctx.shadowColor = dColor;
            ctx.shadowBlur  = isSelected ? 10 : 0;
            ctx.fillText(`[ ${dLabel} ]`, cx, y + 24);
            ctx.font = '14px "Press Start 2P", monospace';
        }
        ctx.shadowBlur = 0;
    });
    ctx.textAlign = 'left';
}

function drawHint() {
    const flicker = 0.4 + 0.6 * (0.5 + 0.5 * Math.sin(elapsed * 2.2));
    ctx.globalAlpha = flicker;
    ctx.font        = '10px "Press Start 2P", monospace';
    ctx.textAlign   = 'center';
    ctx.fillStyle   = LIME_MID;
    ctx.fillText('- PRESS SPACE TO SELECT -', canvas.width / 2, canvas.height - 40);
    ctx.globalAlpha = 1;
}

// ─── Game entities ────────────────────────────────────────────────────────────
let player, playerBullets, aliens, alienBullets, eggs;
let score, lives, alienDir, alienShootTimer;
let gameOver  = false;
let gameWon   = false;
let finalScore = 0;
let currentWave = 0;
let timeLeft    = 0;
let waveTransition = false;
let waveTransitionTimer = 0;
let awardedSticker = null;

const PLAYER_W     = 40;
const PLAYER_H     = 28;
const PLAYER_SPEED = 260;

const ALIEN_COLS  = 11;
const ALIEN_ROWS  = 5;
const ALIEN_W     = 36;
const ALIEN_H     = 24;
const ALIEN_PAD_X = 16;
const ALIEN_PAD_Y = 14;

function currentWaveSettings() {
    return DIFF_SETTINGS[diffIndex].waves[currentWave];
}

function initGame() {
    const W  = canvas.width;
    const H  = canvas.height;
    const ds = DIFF_SETTINGS[diffIndex];

    score           = 0;
    lives           = ds.lives;
    alienDir        = 1;
    alienShootTimer = 0;
    gameOver        = false;
    gameWon         = false;
    currentWave     = 0;
    timeLeft        = ds.timeLimit;
    waveTransition  = false;
    awardedSticker  = null;

    player = {
        x: W / 2 - PLAYER_W / 2,
        y: H - 70,
        w: PLAYER_W,
        h: PLAYER_H,
        speed: PLAYER_SPEED,
        shootCooldown: 0,
    };

    playerBullets = [];
    alienBullets  = [];
    eggs          = [];

    spawnWave(W, H);
}

function spawnWave(W, H) {
    aliens       = [];
    alienBullets = [];
    eggs         = [];
    alienDir     = 1;
    alienShootTimer = 0;
    playerBullets = [];

    const totalGridW = ALIEN_COLS * (ALIEN_W + ALIEN_PAD_X) - ALIEN_PAD_X;
    const gridStartX = (W - totalGridW) / 2;
    const gridStartY = 80;

    for (let row = 0; row < ALIEN_ROWS; row++) {
        for (let col = 0; col < ALIEN_COLS; col++) {
            aliens.push({
                x:     gridStartX + col * (ALIEN_W + ALIEN_PAD_X),
                y:     gridStartY + row * (ALIEN_H + ALIEN_PAD_Y),
                w:     ALIEN_W,
                h:     ALIEN_H,
                row:   row,
                alive: true,
            });
        }
    }
}

// ─── Drawing helpers ──────────────────────────────────────────────────────────

function drawPlayer() {
    const p = player;
    ctx.shadowColor = LIME;
    ctx.shadowBlur  = 12;
    ctx.fillStyle   = LIME;

    ctx.fillRect(p.x + p.w * 0.3,  p.y + p.h * 0.4,  p.w * 0.4,  p.h * 0.6);
    ctx.fillRect(p.x,               p.y + p.h * 0.55, p.w * 0.35, p.h * 0.45);
    ctx.fillRect(p.x + p.w * 0.65, p.y + p.h * 0.55, p.w * 0.35, p.h * 0.45);
    ctx.fillRect(p.x + p.w * 0.44, p.y,               p.w * 0.12, p.h * 0.45);

    ctx.shadowBlur = 0;
}

function drawAlien(a, t) {
    if (!a.alive) return;

    const waveColors = [
        ['#ff4444', '#ff8800', '#ffdd00', '#00ccff', '#cc88ff'],
        ['#ff6666', '#ffaa00', '#ffee44', '#44ddff', '#dd99ff'],
        ['#ff2222', '#ff6600', '#ffcc00', '#00eeff', '#ee66ff'],
    ];
    const col = waveColors[currentWave][a.row % 5];

    ctx.fillStyle   = col;
    ctx.shadowColor = col;
    ctx.shadowBlur  = 8 + currentWave * 4;

    const anim = Math.floor(t * 2) % 2;
    const x = a.x, y = a.y, w = a.w, h = a.h;

    if (anim === 0) {
        ctx.fillRect(x + w*0.2, y,          w*0.6, h*0.25);
        ctx.fillRect(x,          y + h*0.25, w,     h*0.5);
        ctx.fillRect(x + w*0.1, y + h*0.75, w*0.2, h*0.25);
        ctx.fillRect(x + w*0.7, y + h*0.75, w*0.2, h*0.25);
        ctx.fillStyle = BG;
        ctx.fillRect(x + w*0.25, y + h*0.3, w*0.18, h*0.22);
        ctx.fillRect(x + w*0.57, y + h*0.3, w*0.18, h*0.22);
    } else {
        ctx.fillRect(x + w*0.2,  y,          w*0.6,  h*0.25);
        ctx.fillRect(x,           y + h*0.25, w,      h*0.5);
        ctx.fillRect(x - w*0.1,  y + h*0.75, w*0.25, h*0.25);
        ctx.fillRect(x + w*0.85, y + h*0.75, w*0.25, h*0.25);
        ctx.fillStyle = BG;
        ctx.fillRect(x + w*0.25, y + h*0.3, w*0.18, h*0.22);
        ctx.fillRect(x + w*0.57, y + h*0.3, w*0.18, h*0.22);
    }

    ctx.shadowBlur = 0;
}

function drawBullet(b, color) {
    ctx.fillStyle   = color;
    ctx.shadowColor = color;
    ctx.shadowBlur  = 8;
    ctx.fillRect(b.x - 2, b.y - 6, 4, 12);
    ctx.shadowBlur  = 0;
}

// ─── Pixelated 16×16 pixel heart ────────────────────────────────────────
//  Heart pixel map (1 = filled, 0 = empty)
const HEART_MAP = [
    [0,1,1,0,0,1,1,0],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [0,1,1,1,1,1,1,0],
    [0,0,1,1,1,1,0,0],
    [0,0,0,1,1,0,0,0],
    [0,0,0,0,0,0,0,0],
];

function drawPixelHeart(x, y, pixelSize, color) {
    ctx.fillStyle   = color;
    ctx.shadowColor = color;
    ctx.shadowBlur  = 8;
    HEART_MAP.forEach((row, ry) => {
        row.forEach((px, rx) => {
            if (px) ctx.fillRect(
                x + rx * pixelSize,
                y + ry * pixelSize,
                pixelSize,
                pixelSize
            );
        });
    });
    ctx.shadowBlur = 0;
}

// ─── Pixelated egg — oval, 8×10 pixels ─────────────────────────
const EGG_MAP = [
    [0,0,0,1,1,0,0,0],
    [0,0,1,1,1,1,0,0],
    [0,1,1,1,1,1,1,0],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [1,1,1,1,1,1,1,1],
    [0,1,1,1,1,1,1,0],
];

// 1 = colored dot, 0 = shell color
const EGG_DOTS = [
    [0,0,0,0,0,0,0,0],
    [0,0,1,0,0,0,0,0],
    [0,1,1,0,0,0,0,0],
    [0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,1,1],
    [0,0,0,0,0,1,1,1],
    [1,1,0,0,0,1,1,1],
    [1,1,1,0,0,0,1,1],
    [0,1,1,1,0,0,0,0],
    [0,0,1,1,0,0,0,0],
];

function drawPixelEgg(x, y, pixelSize, shellColor, dotColor) {
    const ps = Math.round(pixelSize) || 1;
    const ox = Math.round(x);
    const oy = Math.round(y);

    // Shell
    ctx.fillStyle   = shellColor;
    ctx.shadowColor = shellColor;
    ctx.shadowBlur  = 6;
    EGG_MAP.forEach((row, ry) => {
        row.forEach((px, rx) => {
            if (px) ctx.fillRect(
                ox + rx * ps,
                oy + ry * ps,
                ps + 0.5,
                ps + 0.5
            );
        });
    });

    // Dots
    ctx.fillStyle   = dotColor;
    ctx.shadowColor = dotColor;
    ctx.shadowBlur  = 3;
    EGG_DOTS.forEach((row, ry) => {
        row.forEach((px, rx) => {
            if (px && EGG_MAP[ry][rx]) ctx.fillRect(
                ox + rx * ps,
                oy + ry * ps,
                ps + 0.5,
                ps + 0.5
            );
        });
    });

    ctx.shadowBlur = 0;
}

// ─── HUD ─────────────────────────────────────────────────────────────────────
function drawHUD() {
    const W = canvas.width;

    // Score
    ctx.font      = '13px "Press Start 2P", monospace';
    ctx.fillStyle = '#ffffff';
    ctx.textAlign = 'left';
    ctx.fillText(`SCORE  ${score}`, 20, 30);

    // Wave
    ctx.fillStyle = DIFF_COLORS[diffIndex];
    ctx.font      = '11px "Press Start 2P", monospace';
    ctx.fillText(`WAVE ${currentWave + 1}/${TOTAL_WAVES}`, 20, 52);

    // Difficulty
    ctx.textAlign = 'right';
    ctx.font      = '13px "Press Start 2P", monospace';
    ctx.fillStyle = DIFF_COLORS[diffIndex];
    ctx.fillText(DIFFICULTIES[diffIndex], W - 20, 30);

    // Timer
    const tSecs    = Math.ceil(timeLeft);
    const isUrgent = timeLeft <= 10;
    const timerColor = isUrgent
        ? `rgb(255, ${Math.floor(40 + 40 * Math.sin(elapsed * 8))}, 40)`
        : '#ffffff';

    ctx.font        = '13px "Press Start 2P", monospace';
    ctx.fillStyle   = timerColor;
    ctx.shadowColor = isUrgent ? '#ff0000' : 'transparent';
    ctx.shadowBlur  = isUrgent ? 16 : 0;
    ctx.fillText(`${tSecs}s`, W - 20, 52);
    ctx.shadowBlur  = 0;

    // Pixelated hearts — each heart is 8×8 pixels, pixel size = 4px → 32×28px total
    const pixSz    = 4;
    const heartW   = 8 * pixSz;   // 32px
    const heartH   = 8 * pixSz;   // 32px
    const heartGap = 8;
    const totalW   = lives * (heartW + heartGap) - heartGap;
    let hx         = W / 2 - totalW / 2;
    const hy       = 8;

    for (let i = 0; i < lives; i++) {
        drawPixelHeart(hx, hy, pixSz, LIME);
        hx += heartW + heartGap;
    }
}

// ─── Wave transition ──────────────────────────────────────────────────────────
function drawWaveTransition() {
    const W = canvas.width;
    const H = canvas.height;

    ctx.fillStyle = 'rgba(0,0,16,0.85)';
    ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center';

    ctx.font        = '28px "Press Start 2P", monospace';
    ctx.fillStyle   = LIME;
    ctx.shadowColor = LIME;
    ctx.shadowBlur  = 20;
    ctx.fillText('WAVE CLEARED!', W / 2, H / 2 - 50);

    if (currentWave < TOTAL_WAVES) {
        ctx.shadowBlur  = 0;
        ctx.font        = '16px "Press Start 2P", monospace';
        ctx.fillStyle   = '#ffffff';
        ctx.fillText(`WAVE ${currentWave + 1} INCOMING...`, W / 2, H / 2 + 10);
    }

    const dotsTotal   = 3;
    const dotProgress = 1 - (waveTransitionTimer / 2.5);
    const dotsLit     = Math.ceil(dotProgress * dotsTotal);
    ctx.font      = '20px "Press Start 2P", monospace';
    ctx.fillStyle = LIME_MID;
    ctx.shadowBlur = 0;
    let dots = '';
    for (let i = 0; i < dotsTotal; i++) dots += i < dotsLit ? '● ' : '○ ';
    ctx.fillText(dots.trim(), W / 2, H / 2 + 60);
    ctx.textAlign = 'left';
}

// ─── Collision ────────────────────────────────────────────────────────────────
function rectsOverlap(ax, ay, aw, ah, bx, by, bw, bh) {
    return ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by;
}

// ─── Game update ──────────────────────────────────────────────────────────────
const keys = {};
document.addEventListener('keydown', e => { keys[e.code] = true;  });
document.addEventListener('keyup',   e => { keys[e.code] = false; });

function updateGame(dt) {
    if (gameOver || gameWon) return;

    const W  = canvas.width;
    const H  = canvas.height;
    const ds = DIFF_SETTINGS[diffIndex];
    const ws = currentWaveSettings();

    if (waveTransition) {
        waveTransitionTimer -= dt;
        if (waveTransitionTimer <= 0) {
            waveTransition = false;
            spawnWave(W, H);
        }
        return;
    }

    // Timer
    timeLeft -= dt;
    if (timeLeft <= 0) {
        timeLeft   = 0;
        gameOver   = true;
        finalScore = score;
        playSound('gameOver', 0.7);
        return;
    }

    // Player movement
    if ((keys['ArrowLeft']  || keys['KeyA']) && player.x > 0)
        player.x -= player.speed * dt;
    if ((keys['ArrowRight'] || keys['KeyD']) && player.x + player.w < W)
        player.x += player.speed * dt;
    if ((keys['ArrowUp']    || keys['KeyW']) && player.y > H / 2)
        player.y -= player.speed * dt;
    if ((keys['ArrowDown']  || keys['KeyS']) && player.y + player.h < H - 40)
        player.y += player.speed * dt;

    // Player shoot
    player.shootCooldown -= dt;
    if (keys['Space'] && player.shootCooldown <= 0) {
        playerBullets.push({ x: player.x + player.w / 2, y: player.y });
        player.shootCooldown = 0.3;
        playSound('shoot', 0.3);
    }

    playerBullets.forEach(b => { b.y -= ds.bulletSpeed * dt; });
    playerBullets = playerBullets.filter(b => b.y > -10);

    // Alien movement
    const aliveAliens = aliens.filter(a => a.alive);

    if (aliveAliens.length === 0) {
        if (currentWave < TOTAL_WAVES - 1) {
            currentWave++;
            waveTransition      = true;
            waveTransitionTimer = 2.5;
            playSound('waveClear', 0.6);
        } else {
            // Victory — add the remaining time to the score
            const timeBonus = Math.floor(timeLeft) * (diffIndex + 1) * 5;
            finalScore = score + timeBonus;
            gameWon    = true;
            playSound('win', 0.7);
        }
        return;
    }

    let minX = Infinity, maxX = -Infinity;
    aliveAliens.forEach(a => {
        minX = Math.min(minX, a.x);
        maxX = Math.max(maxX, a.x + a.w);
    });

    const killBonus = (1 - aliveAliens.length / (ALIEN_COLS * ALIEN_ROWS)) * ws.alienSpeed * 1.2;
    const speed     = ws.alienSpeed + killBonus;

    let dropDown = false;
    if ((alienDir > 0 && maxX >= W - 10) || (alienDir < 0 && minX <= 10)) {
        dropDown  = true;
        alienDir *= -1;
    }

    aliens.forEach(a => {
        if (!a.alive) return;
        a.x += alienDir * speed * dt;
        if (dropDown) a.y += 20;
    });

    aliveAliens.forEach(a => {
        if (a.y + a.h >= H - 40) {
            // Aliens reached the bottom of the screen → instant game over
            gameOver = true;
            finalScore = score;
            playSound('gameOver', 0.7);
        }
    });

    // Alien shooting
    alienShootTimer -= dt;
    if (alienShootTimer <= 0) {
        alienShootTimer = ws.alienShootInterval * (0.7 + Math.random() * 0.6);

        const cols = {};
        aliveAliens.forEach(a => {
            const key = Math.round(a.x / 5) * 5;
            if (!cols[key] || a.y > cols[key].y) cols[key] = a;
        });
        const shooters = Object.values(cols);

        for (let i = 0; i < ws.bulletsPerShot && shooters.length; i++) {
            const shooter = shooters[Math.floor(Math.random() * shooters.length)];
            alienBullets.push({
                x: shooter.x + shooter.w / 2,
                y: shooter.y + shooter.h,
            });
        }
    }

    alienBullets.forEach(b => { b.y += ds.bulletSpeed * ds.alienBulletMult * dt; });
    alienBullets = alienBullets.filter(b => b.y < H + 10);

    // Collisions: player bullets vs aliens
    playerBullets.forEach(b => {
        aliens.forEach(a => {
            if (!a.alive) return;
            if (rectsOverlap(b.x - 2, b.y - 6, 4, 12, a.x, a.y, a.w, a.h)) {
                a.alive = false;
                b.y     = -999;
                score  += (ALIEN_ROWS - a.row) * 10 * (diffIndex + 1) * (currentWave + 1);
                playSound('hit', 0.4);

                if (Math.random() < ds.eggDropChance) {
                    eggs.push({
                        x: a.x + a.w / 2,
                        y: a.y + a.h / 2,
                        w: 22,
                        h: 28,
                    });
                }
            }
        });
    });
    playerBullets = playerBullets.filter(b => b.y > -10);

    // Collisions: alien body vs player body → instant game over
    aliveAliens.forEach(a => {
        if (rectsOverlap(a.x, a.y, a.w, a.h, player.x, player.y, player.w, player.h)) {
            gameOver   = true;
            finalScore = score;
            playSound('gameOver', 0.7);
        }
    });

    // Eggs: fall and get collected by player
    eggs.forEach(egg => { egg.y += (ds.bulletSpeed * 0.35) * dt; });
    eggs = eggs.filter(egg => {
        if (rectsOverlap(egg.x - egg.w / 2, egg.y - egg.h / 2, egg.w, egg.h,
                          player.x, player.y, player.w, player.h)) {
            score += ds.eggScore;
            playSound('sticker', 0.4);
            return false;
        }
        return egg.y < H + 20;
    });

    // Collisions: alien bullets vs player
    alienBullets.forEach(b => {
        if (rectsOverlap(b.x - 2, b.y - 6, 4, 12, player.x, player.y, player.w, player.h)) {
            b.y = H + 999;
            lives--;
            if (lives <= 0) { gameOver = true; finalScore = score; playSound('gameOver', 0.7); }
            else { playSound('lifeLost', 0.5); player.x = W / 2 - PLAYER_W / 2; player.y = H - 70; }
        }
    });
    alienBullets = alienBullets.filter(b => b.y < H + 10);
}

// ─── Draw game ────────────────────────────────────────────────────────────────
function drawGame(t) {
    const W = canvas.width;
    const H = canvas.height;

    ctx.fillStyle = BG;
    ctx.fillRect(0, 0, W, H);

    ctx.strokeStyle = LIME_DIM;
    ctx.lineWidth   = 1;
    ctx.beginPath();
    ctx.moveTo(0, H - 40);
    ctx.lineTo(W, H - 40);
    ctx.stroke();

    drawHUD();
    drawPlayer();
    aliens.forEach(a => drawAlien(a, t));
    playerBullets.forEach(b => drawBullet(b, '#ffffff'));
    alienBullets.forEach(b  => drawBullet(b, '#ff4444'));
    eggs.forEach(egg => drawPixelEgg(egg.x - egg.w / 2, egg.y - egg.h / 2, egg.w / 8, 'white', 'lime'));

    if (waveTransition) {
        drawWaveTransition();
    } else if (gameOver || gameWon) {
        drawEndScreen();
    }
}

function drawEndScreen() {
    const W = canvas.width;
    const H = canvas.height;

    ctx.fillStyle = 'rgba(0,0,16,0.78)';
    ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center';

    if (gameWon) {
        ctx.font        = '32px "Press Start 2P", monospace';
        ctx.fillStyle   = LIME;
        ctx.shadowColor = LIME;
        ctx.shadowBlur  = 24;
        ctx.fillText('YOU WIN!', W / 2, H / 2 - 60);
    } else {
        ctx.font        = '32px "Press Start 2P", monospace';
        ctx.fillStyle   = '#ff4444';
        ctx.shadowColor = '#ff4444';
        ctx.shadowBlur  = 24;
        ctx.fillText('GAME OVER', W / 2, H / 2 - 60);
    }

    ctx.shadowBlur  = 0;
    ctx.font        = '16px "Press Start 2P", monospace';
    ctx.fillStyle   = '#ffffff';
    ctx.fillText(`SCORE: ${finalScore}`, W / 2, H / 2);

    ctx.font      = '12px "Press Start 2P", monospace';
    ctx.fillStyle = DIFF_COLORS[diffIndex];
    ctx.fillText(`DIFFICULTY: ${DIFFICULTIES[diffIndex]}`, W / 2, H / 2 + 36);

    const flicker   = 0.4 + 0.6 * (0.5 + 0.5 * Math.sin(elapsed * 2.5));
    ctx.font        = '11px "Press Start 2P", monospace';
    ctx.fillStyle   = LIME_MID;
    ctx.globalAlpha = flicker;
    ctx.fillText('PRESS SPACE TO CONTINUE', W / 2, H / 2 + 80);
    ctx.globalAlpha = 1;
    ctx.textAlign   = 'left';
}

// ─── Sticker screen ───────────────────────────────────────────────────────────
function drawStickerScreen() {
    const W = canvas.width;
    const H = canvas.height;

    ctx.fillStyle = BG;
    ctx.fillRect(0, 0, W, H);
    drawStarsCanvas(0);
    ctx.textAlign = 'center';

    if (awardedSticker) {
        const rarityColors = { common: '#aaaaaa', rare: '#4488ff', epic: '#cc44ff' };
        const rc = rarityColors[awardedSticker.rarity] || LIME;

        ctx.font        = '24px "Press Start 2P", monospace';
        ctx.fillStyle   = rc;
        ctx.shadowColor = rc;
        ctx.shadowBlur  = 20;
        ctx.fillText('STICKER EARNED!', W / 2, H / 2 - 100);

        ctx.shadowBlur  = 8;
        ctx.font        = '20px "Press Start 2P", monospace';
        ctx.fillStyle   = '#ffffff';
        ctx.fillText(awardedSticker.name, W / 2, H / 2 - 50);

        ctx.font        = '14px "Press Start 2P", monospace';
        ctx.fillStyle   = rc;
        ctx.shadowColor = rc;
        ctx.shadowBlur  = 12;
        ctx.fillText(`[ ${awardedSticker.rarity.toUpperCase()} ]`, W / 2, H / 2 - 10);

        ctx.shadowBlur  = 0;
        ctx.font        = '11px "Press Start 2P", monospace';
        ctx.fillStyle   = '#888888';
        ctx.fillText(`Collection: ${awardedSticker.collection}`, W / 2, H / 2 + 30);
    } else {
        ctx.shadowBlur  = 0;
        ctx.font        = '20px "Press Start 2P", monospace';
        ctx.fillStyle   = '#888888';
        ctx.fillText('NO STICKER THIS TIME', W / 2, H / 2 - 40);
        ctx.font        = '12px "Press Start 2P", monospace';
        ctx.fillStyle   = '#555555';
        ctx.fillText('Score higher to earn stickers!', W / 2, H / 2);
    }

    ctx.shadowBlur  = 0;
    ctx.font        = '13px "Press Start 2P", monospace';
    ctx.fillStyle   = '#ffffff';
    ctx.fillText(`FINAL SCORE: ${finalScore}`, W / 2, H / 2 + 80);

    const flicker   = 0.4 + 0.6 * (0.5 + 0.5 * Math.sin(elapsed * 2.2));
    ctx.globalAlpha = flicker;
    ctx.font        = '10px "Press Start 2P", monospace';
    ctx.fillStyle   = LIME_MID;
    ctx.fillText('PRESS SPACE TO RETURN TO MENU', W / 2, H / 2 + 130);
    ctx.globalAlpha = 1;
    ctx.textAlign   = 'left';
}

// ─── Score submission ─────────────────────────────────────────────────────────
let scoreSubmitted = false;

function submitScore(scoreVal, difficulty, won) {
    if (scoreSubmitted) return;
    scoreSubmitted = true;

    const csrfToken = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];

    fetch('/api/game-over/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken':  csrfToken || '',
        },
        body: JSON.stringify({ score: scoreVal, difficulty, won }),
    })
    .then(r => r.json())
    .then(data => {
        awardedSticker = data.sticker || null;
        phase = 'sticker';
        if (awardedSticker) playSound('sticker', 0.6);
    })
    .catch(() => {
        awardedSticker = null;
        phase = 'sticker';
    });
}

// ─── Main loop ────────────────────────────────────────────────────────────────
function mainLoop(timestamp) {
    if (!startTime)     startTime     = timestamp;
    if (!lastTimestamp) lastTimestamp = timestamp;

    const dt = Math.min((timestamp - lastTimestamp) / 1000, 0.05);
    elapsed  = (timestamp - startTime) / 1000;
    lastTimestamp = timestamp;

    ctx.fillStyle = BG;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    if (phase === 'title') {
        drawStarsCanvas(dt);
        drawTitle();
        drawMenu();
        drawHint();
    } else if (phase === 'game') {
        updateGame(dt);
        drawGame(elapsed);
        if ((gameOver || gameWon) && !scoreSubmitted) {
            submitScore(finalScore, DIFFICULTIES[diffIndex], gameWon);
        }
    } else if (phase === 'sticker') {
        drawStickerScreen();
    }

    rafId = requestAnimationFrame(mainLoop);
}

// ─── Input ────────────────────────────────────────────────────────────────────
document.addEventListener('keydown', e => {
    if (e.code === 'Space') {
        e.preventDefault();

        if (phase === 'title') {
            if (selectedItem === 0) {
                phase          = 'game';
                scoreSubmitted = false;
                startTime      = null;
                lastTimestamp  = null;
                initGame();
            } else {
                diffIndex = (diffIndex + 1) % DIFFICULTIES.length;
            }
            return;
        }

        if (phase === 'sticker') {
            phase         = 'title';
            startTime     = null;
            lastTimestamp = null;
            return;
        }
    }

    if (phase === 'title') {
        if (e.code === 'ArrowUp'   || e.code === 'KeyW')
            selectedItem = (selectedItem - 1 + MENU_ITEMS.length) % MENU_ITEMS.length;
        if (e.code === 'ArrowDown' || e.code === 'KeyS')
            selectedItem = (selectedItem + 1) % MENU_ITEMS.length;
    }
});

window.addEventListener('keydown', e => {
    if (['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key))
        e.preventDefault();
});

// ─── Blocking right-click during the game ───────────────────────────────────────
canvas.addEventListener('contextmenu', e => {
    if (phase === 'game') e.preventDefault();
});

// ─── Boot ─────────────────────────────────────────────────────────────────────
function boot() {
    resize();
    canvas.setAttribute('tabindex', '0');
    canvas.style.outline = 'none';
    canvas.focus();
    canvas.addEventListener('click', () => canvas.focus());
    rafId = requestAnimationFrame(mainLoop);
}


// ─── Audio System ─────────────────────────────────────────────────────────────
/*
    Author: Marta Runtić
    Date: 11.07.2026.
    Description: System for playing sound effects.
           Preview URLs are fetched from the Django backend (/api/sound-urls/)
           which internally communicates with the Freesound API using the API key
           from the .env file. JS never sees the API key or directly contacts
           Freesound.
*/

const SOUND_VOLUMES = {
    shoot:     0.3,
    hit:       0.1,
    lifeLost:  0.5,
    gameOver:  0.7,
    waveClear: 0.6,
    win:       0.7,
    sticker:   0.6,
};

const audioCache = {};
let soundEnabled = true;

function playSound(key) {
    if (!soundEnabled) return;
    const cached = audioCache[key];
    if (!cached) return;
    const clone = cached.cloneNode();
    clone.volume = SOUND_VOLUMES[key] ?? 0.4;
    clone.play().catch(() => {});
}

// Fetches URLs from the server and loads Audio objects
function loadSoundsFromServer() {
    return fetch('/api/sound-urls/')
        .then(r => r.json())
        .then(data => {
            const urls = data.urls || {};
            const promises = Object.entries(urls).map(([key, url]) => {
                return new Promise(resolve => {
                    const audio = new Audio(url);
                    audio.addEventListener('canplaythrough', () => {
                        audioCache[key] = audio;
                        resolve();
                    }, { once: true });
                    audio.addEventListener('error', () => resolve(), { once: true });
                    audio.load();
                });
            });
            return Promise.all(promises);
        })
        .catch(() => { soundEnabled = false; });
}

// ─── Boot — waits for the font and sounds before starting ────────────────────────────────────
document.fonts.ready.then(() => {
    loadSoundsFromServer()
        .finally(() => boot());
});