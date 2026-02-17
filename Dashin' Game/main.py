#!/usr/bin/env python3
import pygame
import random
import sys
import math

# Initialize
pygame.init()
WIDTH, HEIGHT = 800, 500
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ball Dash: Kinetic Ultimate")
clock = pygame.time.Clock()

# --- Constants ---
GRAVITY = 0.6
JUMP_STRENGTH = -12
PROJECTILE_SPEED = 14
SCROLL_START = 5.0
FIXED_X = 150
BOSS_MAX_HP = 200 

# --- Colors ---
WHITE, BLACK, RED = (255, 255, 255), (0, 0, 0), (255, 50, 50)
PURPLE, CYAN, YELLOW = (160, 32, 240), (0, 200, 255), (255, 255, 0)
ORANGE, DEEP_RED = (255, 100, 0), (120, 0, 0)
NAVY = (5, 5, 15)

# --- Classes ---

class Explosion:
    def __init__(self, x, y, color, is_big=False, is_spark=False):
        count = 45 if is_big else (8 if is_spark else 22)
        self.particles = []
        for _ in range(count):
            speed = random.uniform(2, 6) if is_spark else random.uniform(-8, 8)
            self.particles.append([[x, y], [random.uniform(-speed, speed), random.uniform(-speed, speed)], random.randint(2, 6)])
        self.timer = 15 if is_spark else 30
        
    def update(self):
        for p in self.particles: 
            p[0][0] += p[1][0]
            p[0][1] += p[1][1]
            p[2] -= 0.2
        self.timer -= 1
        
    def draw(self, surface, offset=(0,0)):
        for p in self.particles:
            if p[2] > 0: 
                pygame.draw.circle(surface, random.choice([RED, ORANGE, YELLOW, WHITE]), 
                                   (int(p[0][0] + offset[0]), int(p[0][1] + offset[1])), int(p[2]))

class Platform:
    def __init__(self, x, y, width, color, is_jump_pad=False):
        self.x, self.y, self.width, self.height = float(x), y, width, 20
        self.color, self.is_jump_pad = (YELLOW if is_jump_pad else color), is_jump_pad
        
    def move(self, speed): self.x -= speed
    def get_rect(self): return pygame.Rect(int(self.x), int(self.y), self.width, self.height)
    
    def draw(self, surface, offset=(0,0)):
        rect = self.get_rect()
        rect.x += offset[0]; rect.y += offset[1]
        pygame.draw.rect(surface, self.color, rect, border_radius=4)
        pygame.draw.rect(surface, WHITE, (rect.x, rect.y, self.width, 4), border_radius=4)

class Gift:
    TYPES = [("SPEED", (0, 255, 100)), ("8JUMP", (200, 0, 255)), ("PORTAL", (0, 100, 255)), 
             ("KILLALL", (255, 50, 50)), ("GHOST", (255, 255, 255)), ("LASER", YELLOW), ("SHIELD", CYAN)]
    def __init__(self, x, y):
        self.type, self.color = random.choice(self.TYPES)
        self.rect = pygame.Rect(x, y, 30, 30)
        
    def move(self, speed): self.rect.x -= speed
    
    def draw(self, surface, offset=(0,0)):
        draw_rect = self.rect.copy()
        draw_rect.x += offset[0]; draw_rect.y += offset[1]
        pygame.draw.rect(surface, self.color, draw_rect, border_radius=5)
        pygame.draw.rect(surface, WHITE, draw_rect, 2, border_radius=5)

class Projectile:
    def __init__(self, x, y, dx, dy, is_laser=False, color=YELLOW):
        self.x, self.y, self.dx, self.dy = x, y, dx, dy
        self.radius, self.is_laser, self.color = (15 if is_laser else 6), is_laser, color
        
    def update(self): self.x += self.dx; self.y += self.dy
    
    def draw(self, surface, offset=(0,0)): 
        pygame.draw.circle(surface, self.color, (int(self.x + offset[0]), int(self.y + offset[1])), self.radius)
        if self.is_laser:
            s = pygame.Surface((self.radius*4, self.radius*4), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 255, 0, 50), (self.radius*2, self.radius*2), self.radius*2)
            surface.blit(s, (int(self.x + offset[0] - self.radius*2), int(self.y + offset[1] - self.radius*2)))

class Opponent:
    def __init__(self, is_boss=False, is_helper=False):
        self.is_boss, self.is_helper = is_boss, is_helper
        self.radius = 55 if is_boss else (28 if is_helper else 18)
        self.color = PURPLE if is_boss else (BLACK if is_helper else RED)
        self.x, self.y, self.vel_y = WIDTH + 100, HEIGHT // 2, 0
        self.hp = BOSS_MAX_HP if is_boss else (40 if is_helper else 1)
        self.shoot_timer = random.randint(30, 60)
        self.dx, self.dy = random.uniform(-1, 1), random.uniform(-2, 2)

    def move(self, scroll_speed, platforms):
        if self.is_boss:
            self.vel_y += GRAVITY; self.y += self.vel_y
            if self.x > WIDTH - 180: self.x -= 2
            for plat in platforms:
                pr = plat.get_rect()
                if pr.colliderect(pygame.Rect(self.x-self.radius, self.y, self.radius*2, self.radius+10)) and self.vel_y > 0:
                    self.y, self.vel_y = pr.top - self.radius, JUMP_STRENGTH
            if self.y > HEIGHT - 80: self.vel_y = JUMP_STRENGTH
        else:
            self.x -= (3.8 + scroll_speed) + self.dx
            self.y += self.dy
            if self.y < 50 or self.y > HEIGHT - 50: self.dy *= -1

    def draw(self, surface, offset=(0,0)):
        pygame.draw.circle(surface, self.color, (int(self.x + offset[0]), int(self.y + offset[1])), self.radius)
        if self.is_helper:
            pygame.draw.circle(surface, CYAN, (int(self.x + offset[0]), int(self.y + offset[1])), self.radius, 3)

def spawn_platform(x_pos):
    return Platform(x_pos, random.randint(220, HEIGHT - 100), random.randint(160, 260), (100, 200, 255), random.random() < 0.2)

# --- Main Game ---

def run_game():
    gems, player_hp = 0, 3
    ball_pos, ball_vel_y = [FIXED_X, HEIGHT // 3], 0
    jumps_left, max_jumps = 3, 3
    invul_timer, ghost_timer, laser_timer, speed_timer = 0, 0, 0, 0
    shield_active = False
    combo, combo_timer = 0, 0
    dash_timer, countdown = 0, 0
    shake_intensity = 0
    paused, lost, won = False, False, False
    waiting_to_start = True # NEW: Game starts paused
    
    platforms = [spawn_platform(i * 350 + 400) for i in range(5)]
    opponents, projectiles, enemy_projs, gifts, runner_trail, explosions = [], [], [], [], [], []
    boss = None
    boss_spawn_time, helper_count = 0, 0
    stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), random.random()] for _ in range(50)]
    
    font = pygame.font.SysFont("Impact", 24)
    big_font = pygame.font.SysFont("Impact", 80)
    btn_shoot_ui = pygame.Rect(40, HEIGHT - 110, 80, 80)
    btn_jump_ui = pygame.Rect(WIDTH - 120, HEIGHT - 110, 80, 80)

    def fire_double():
        projectiles.append(Projectile(ball_pos[0]+20, ball_pos[1]-8, PROJECTILE_SPEED, -0.4))
        projectiles.append(Projectile(ball_pos[0]+20, ball_pos[1]+8, PROJECTILE_SPEED, 0.4))

    while True:
        screen.fill(NAVY)
        m_pos = pygame.mouse.get_pos()
        
        offset = [0, 0]
        if shake_intensity > 0:
            offset = [random.randint(-shake_intensity, shake_intensity), random.randint(-shake_intensity, shake_intensity)]
            shake_intensity -= 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and jumps_left > 0:
                    ball_vel_y, jumps_left = JUMP_STRENGTH, jumps_left - 1
                if event.key == pygame.K_f: fire_double()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if waiting_to_start:
                    waiting_to_start = False
                    game_start_time = pygame.time.get_ticks()
                elif (lost or won):
                    if pygame.Rect(WIDTH//2 - 150, 300, 300, 50).collidepoint(m_pos): return
                elif countdown <= 0:
                    if btn_jump_ui.collidepoint(event.pos) and jumps_left > 0:
                        ball_vel_y, jumps_left = JUMP_STRENGTH, jumps_left - 1
                    if btn_shoot_ui.collidepoint(event.pos): fire_double()

        if not (paused or lost or won or waiting_to_start) and countdown <= 0:
            dash_timer += 1
            if combo_timer > 0: combo_timer -= 1
            else: combo = 0
            
            if dash_timer % 600 == 0: gems += 5
            if invul_timer > 0: invul_timer -= 1
            if ghost_timer > 0: ghost_timer -= 1
            if laser_timer > 0:
                laser_timer -= 1
                if dash_timer % 6 == 0: fire_double()
            
            curr_scroll = SCROLL_START * 2 if speed_timer > 0 else SCROLL_START
            if speed_timer > 0: speed_timer -= 1

            for star in stars:
                star[0] -= curr_scroll * star[2]
                if star[0] < 0: star[0] = WIDTH; star[1] = random.randint(0, HEIGHT)

            ball_vel_y += GRAVITY; ball_pos[1] += ball_vel_y
            runner_trail.append((int(ball_pos[0]), int(ball_pos[1])))
            if len(runner_trail) > 12: runner_trail.pop(0)

            if ball_pos[1] > HEIGHT + 20:
                player_hp -= 1
                shake_intensity = 15
                if player_hp > 0: ball_pos, ball_vel_y, countdown = [FIXED_X, 50], 0, 180
                else: lost = True

            # Boss Spawn Logic
            if (pygame.time.get_ticks() - game_start_time) > 20000 and not boss:
                boss = Opponent(is_boss=True); opponents.append(boss)
                boss_spawn_time = pygame.time.get_ticks()
                shake_intensity = 25

            if boss and helper_count < 15: 
                if (pygame.time.get_ticks() - boss_spawn_time) > (2000 * (helper_count + 1)):
                    opponents.append(Opponent(is_helper=True)); helper_count += 1

            # Enemy AI (Modified to shoot towards the player)
            for opp in opponents:
                opp.shoot_timer -= 1
                if opp.shoot_timer <= 0:
                    # Calculate angle to player
                    angle = math.atan2(ball_pos[1] - opp.y, ball_pos[0] - opp.x)
                    if opp.is_boss:
                        opp.shoot_timer = 80
                        for i in range(4):
                            # Using 8 as bullet speed
                            enemy_projs.append(Projectile(opp.x, opp.y, math.cos(angle)*8, math.sin(angle)*8, color=PURPLE))
                    elif opp.is_helper:
                        opp.shoot_timer = 90
                        enemy_projs.append(Projectile(opp.x, opp.y, math.cos(angle)*9, math.sin(angle)*9, color=CYAN))

            if random.random() < 0.04 and not boss: opponents.append(Opponent())
            if random.random() < 0.006: gifts.append(Gift(WIDTH+50, random.randint(100, 400)))

            # Projectile Logic
            for p in projectiles[:]:
                p.update()
                hit = False
                for opp in opponents[:]:
                    if math.hypot(p.x-opp.x, p.y-opp.y) < p.radius + opp.radius:
                        explosions.append(Explosion(p.x, p.y, YELLOW, is_spark=True))
                        opp.hp -= (4 if p.is_laser else 1)
                        hit = True
                        if opp.hp <= 0:
                            shake_intensity = 15 if opp.is_boss else 6
                            explosions.append(Explosion(opp.x, opp.y, RED, is_big=opp.is_boss))
                            combo += 1; combo_timer = 120; gems += 10 * combo
                            if opp.is_boss: won, boss = True, None
                            if opp in opponents: opponents.remove(opp)
                        break
                if (hit and not p.is_laser) or p.x > WIDTH + 50 or p.x < -50: 
                    if p in projectiles: projectiles.remove(p)

            # Boss Bullets
            for ep in enemy_projs[:]:
                ep.update()
                if math.hypot(ep.x - ball_pos[0], ep.y - ball_pos[1]) < ep.radius + 15:
                    if ghost_timer <= 0 and invul_timer <= 0:
                        if shield_active: shield_active = False; invul_timer = 40
                        else:
                            player_hp -= 1; ball_pos, ball_vel_y, countdown = [FIXED_X, 50], 0, 180
                            if player_hp <= 0: lost = True
                    if ep in enemy_projs: enemy_projs.remove(ep)
                elif ep.x < -50 or ep.x > WIDTH + 50 or ep.y < -50 or ep.y > HEIGHT + 50:
                    if ep in enemy_projs: enemy_projs.remove(ep)

            # Enemy Collision
            for opp in opponents[:]:
                opp.move(curr_scroll, platforms)
                if ghost_timer <= 0 and invul_timer <= 0 and math.hypot(ball_pos[0]-opp.x, ball_pos[1]-opp.y) < 15 + opp.radius:
                    if shield_active: shield_active = False; invul_timer = 60
                    else:
                        player_hp -= 1; ball_pos, ball_vel_y, countdown = [FIXED_X, 50], 0, 180
                        if player_hp <= 0: lost = True

            for plat in platforms:
                plat.move(curr_scroll)
                if pygame.Rect(ball_pos[0]-15, ball_pos[1]-15, 30, 30).colliderect(plat.get_rect()) and ball_vel_y > 0 and (ball_pos[1]-ball_vel_y) < plat.y:
                    ball_pos[1], ball_vel_y, jumps_left = plat.y - 15, (JUMP_STRENGTH*1.6 if plat.is_jump_pad else 0), max_jumps

            for g in gifts[:]:
                g.move(curr_scroll)
                if pygame.Rect(ball_pos[0]-15, ball_pos[1]-15, 30, 30).colliderect(g.rect):
                    if g.type == "SHIELD": shield_active = True
                    elif g.type == "8JUMP": max_jumps = 8; jumps_left = 8
                    elif g.type == "GHOST": ghost_timer = 480
                    elif g.type == "LASER": laser_timer = 600
                    elif g.type == "SPEED": speed_timer = 300
                    elif g.type == "PORTAL": ball_pos[1] = 50; ball_vel_y = 0
                    elif g.type == "KILLALL": 
                        for o in opponents: 
                            if not o.is_boss: explosions.append(Explosion(o.x, o.y, RED))
                        opponents = [boss] if boss else []
                    if g in gifts: gifts.remove(g)

            for ex in explosions[:]:
                ex.update(); (explosions.remove(ex) if ex.timer <= 0 else None)
            if platforms[0].x + platforms[0].width < 0:
                platforms.pop(0); platforms.append(spawn_platform(WIDTH + 150))

        # --- DRAWING ---
        for star in stars:
            pygame.draw.circle(screen, (70, 70, 100), (int(star[0]), int(star[1])), 1 if star[2] < 0.5 else 2)

        for p in platforms: p.draw(screen, offset)
        for g in gifts: g.draw(screen, offset)
        for p in projectiles: p.draw(screen, offset)
        for ep in enemy_projs: ep.draw(screen, offset)
        for o in opponents: o.draw(screen, offset)
        for ex in explosions: ex.draw(screen, offset)
        
        # Player Trail
        for i, pos in enumerate(runner_trail):
            alpha = int((i/12)*150)
            t_surf = pygame.Surface((30,30), pygame.SRCALPHA)
            pygame.draw.circle(t_surf, (0, 200, 255, alpha), (15,15), 15)
            screen.blit(t_surf, (pos[0]-15 + offset[0], pos[1]-15 + offset[1]))
        
        p_color = (255,255,255,100) if ghost_timer > 0 else CYAN
        pygame.draw.circle(screen, p_color, (int(ball_pos[0] + offset[0]), int(ball_pos[1] + offset[1])), 15)
        if shield_active: pygame.draw.circle(screen, CYAN, (int(ball_pos[0] + offset[0]), int(ball_pos[1] + offset[1])), 22, 2)

        # HUD
        screen.blit(font.render(f"GEMS: {gems}", True, YELLOW), (20, 20))
        if combo > 1: screen.blit(font.render(f"COMBO X{combo}", True, ORANGE), (20, 80))
        for i in range(max(0, player_hp)): pygame.draw.circle(screen, RED, (30 + i*25, 60), 8)
        
        powers = [(ghost_timer, WHITE), (laser_timer, YELLOW), (speed_timer, (0, 255, 100))]
        active_powers = [p for p in powers if p[0] > 0]
        for i, (t, col) in enumerate(active_powers):
            pygame.draw.rect(screen, (30,30,30), (20, 110 + i*14, 100, 8), border_radius=4)
            pygame.draw.rect(screen, col, (20, 110 + i*14, min(100, t//6), 8), border_radius=4)

        if boss:
            pygame.draw.rect(screen, (50,0,0), (WIDTH//2-100, 20, 200, 15), border_radius=5)
            pygame.draw.rect(screen, PURPLE, (WIDTH//2-100, 20, max(0, boss.hp*(200/BOSS_MAX_HP)), 15), border_radius=5)
            screen.blit(font.render("BOSS", True, WHITE), (WIDTH//2-25, 38))

        # Buttons
        def draw_glow_button(rect, color, label):
            s = pygame.Surface((rect.width+10, rect.height+10), pygame.SRCALPHA)
            pygame.draw.rect(s, (*color, 60), (0,0,rect.width+10, rect.height+10), border_radius=20)
            screen.blit(s, (rect.x-5, rect.y-5))
            pygame.draw.rect(screen, (20,20,40), rect, border_radius=15)
            pygame.draw.rect(screen, color, rect, 3, border_radius=15)
            txt = font.render(label, True, color)
            screen.blit(txt, (rect.centerx - txt.get_width()//2, rect.centery - txt.get_height()//2))

        draw_glow_button(btn_shoot_ui, RED, "SHOOT")
        draw_glow_button(btn_jump_ui, CYAN, "JUMP")

        # Start Screen Overlay
        if waiting_to_start:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,20,180))
            screen.blit(overlay, (0,0))
            txt = font.render("CLICK ANYWHERE TO START DASHING", True, WHITE)
            screen.blit(txt, (WIDTH//2 - txt.get_width()//2, HEIGHT//2))

        if countdown > 0 and not (lost or won or waiting_to_start):
            txt = big_font.render(str(math.ceil(countdown/60)), True, WHITE)
            screen.blit(txt, (WIDTH//2 - 20, HEIGHT//2 - 60)); countdown -= 1

        if lost or won:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); overlay.fill((0,0,20,230)); screen.blit(overlay, (0,0))
            res = big_font.render("VICTORY" if won else "GAME OVER", True, WHITE)
            screen.blit(res, (WIDTH//2 - res.get_width()//2, 120))
            score_txt = font.render(f"FINAL GEMS: {gems}", True, YELLOW)
            screen.blit(score_txt, (WIDTH//2 - score_txt.get_width()//2, 220))
            
            btn_rect = pygame.Rect(WIDTH//2-150, 300, 300, 50)
            pygame.draw.rect(screen, (30,50,100), btn_rect, border_radius=10)
            screen.blit(font.render("RESTART", True, WHITE), (WIDTH//2-45, 312))

        pygame.display.flip(); clock.tick(60)

if __name__ == "__main__":
    while True: run_game()